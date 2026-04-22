import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy import func

from src.celery_app import app
from src.scraper import BaseScraper
from src.ai_processor import GeminiProcessor
from src.db.session import SessionLocal
from src.db.models import Product, ProductLink, PriceHistory, Alert
from src.notifications import send_webhook_alert

logger = logging.getLogger("PriceSentinel.Tasks")

async def _async_scrape_process(url: str):
    logger.info(f"Worker start: Scraping URL {url}")
    scraper = BaseScraper(use_proxy=False)
    raw_data = await scraper.fetch_product_data(url)
    
    if not raw_data:
        logger.error(f"Worker falhou ao recuperar os dados da URL: {url}")
        return "Failed to scrape"

    price_clean = float(raw_data["raw_price"].replace("R$ ", "").replace(".", "").replace(",", "."))
    
    # Processamento Inicial com IA
    ai = GeminiProcessor()
    normalized_product = ai.normalize_product(raw_data["raw_title"])
    
    db = SessionLocal()
    try:
        # 1. Verifica/Cria Produto
        prod = db.query(Product).filter(Product.normalized_name == normalized_product.get("normalized_name")).first()
        if not prod:
            prod = Product(
                normalized_name=normalized_product.get("normalized_name", raw_data["raw_title"]),
                brand=normalized_product.get("brand"),
                category=normalized_product.get("category"),
                attributes=normalized_product.get("attributes", {})
            )
            db.add(prod)
            db.flush()

        # 2. Descobre a Média Histórica de 30 dias na base para AQUELE produto
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        avg_query = db.query(func.avg(PriceHistory.price)).join(ProductLink).filter(
            ProductLink.product_id == prod.id,
            PriceHistory.scraped_at >= thirty_days_ago
        ).scalar()
        
        avg_price_30_days = float(avg_query) if avg_query else price_clean
        
        # 3. Análise Profunda com Conselheiro Sênior (IA)
        analysis = ai.analyze_offer_context(
            raw_title=raw_data["raw_title"], 
            price=price_clean, 
            avg_price_30_days=avg_price_30_days,
            comments=raw_data.get("comments", [])
        )

        # 4. Verifica/Cria Link de Produto
        link = db.query(ProductLink).filter(ProductLink.url == url).first()
        if not link:
            link = ProductLink(
                product_id=prod.id,
                url=url,
                raw_title=raw_data["raw_title"]
            )
            db.add(link)
            db.flush()
            
        link.last_scraped_at = datetime.utcnow()

        # 5. Adiciona Histórico de Preço Enriquecido
        history = PriceHistory(
            product_link_id=link.id,
            price=price_clean,
            sentiment_score=analysis.get("sentiment_score", 0.0),
            ai_confidence_score=1.0 if not analysis.get("is_fraud_suspected") else 0.0,
            is_outdated_tech=analysis.get("is_outdated_tech", False),
            ai_analysis_verdict=analysis.get("summary", "Análise não retornou veredito longo.")
        )
        db.add(history)
        
        # 6. Motor de Alertas (Alert Engine Trigger)
        matching_alerts = db.query(Alert).filter(
            Alert.product_id == prod.id,
            Alert.target_price >= price_clean,
            Alert.is_active == True
        ).all()

        for alert in matching_alerts:
            # Notifica os Webhooks dos clientes ativamente engajados nesta meta
            send_webhook_alert(
                product_name=prod.normalized_name,
                target_price=alert.target_price,
                current_price=price_clean,
                recommendation_score=analysis.get("buy_recommendation_score", 0.0),
                ai_verdict=analysis.get("summary", "Verifique o painel local.")
            )
            # Pode marcar `is_active = False` se for notificado 1 vez apenas (Single-fire alert)
            # alert.is_active = False
            
        db.commit()
        logger.info(f"Worker finalizado. Salvou rastreio e Verificou {len(matching_alerts)} Alertas.")
        return "Success"
    except Exception as e:
        db.rollback()
        logger.error(f"Worker erro de banco de dados/Engine: {repr(e)}")
        raise
    finally:
        db.close()

@app.task(bind=True, max_retries=3)
def scrape_product_task(self, url: str):
    try:
        res = asyncio.run(_async_scrape_process(url))
        return res
    except Exception as exc:
        logger.warning(f"Erro ao evadir firewall. Retentando IP e Sessão (60s): {exc}")
        raise self.retry(exc=exc, countdown=60)

@app.task
def trigger_scheduled_scrapes():
    logger.info("⏰ Celery Beat Invocado: Procurando links ativos no DB...")
    db = SessionLocal()
    try:
        active_links = db.query(ProductLink).filter(ProductLink.is_active == True).all()
        logger.info(f"Encontrou {len(active_links)} URLs ativas. Disparando {len(active_links)} tasks...")
        
        for link in active_links:
            scrape_product_task.delay(link.url)
            
    except Exception as e:
        logger.error(f"Erro no Scheduler Beat Database: {repr(e)}")
    finally:
        db.close()
