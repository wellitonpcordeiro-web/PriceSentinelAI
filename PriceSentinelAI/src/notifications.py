import os
import logging
import httpx

logger = logging.getLogger("PriceSentinel.Notifier")

def send_webhook_alert(product_name: str, target_price: float, current_price: float, recommendation_score: float, ai_verdict: str):
    """
    Despacha o alerta para o usuário via Webhook.
    Em desenvolvimento ou sem chave configurada, imprime logs enfeitados no painel do Docker.
    """
    webhook_url = os.getenv("WEBHOOK_URL")
    
    payload = {
        "event": "PRICE_DROP_ALERT_AND_REVIEW",
        "product": product_name,
        "target": target_price,
        "current_price": current_price,
        "buy_recommendation_score": recommendation_score,
        "verdict": ai_verdict
    }

    log_message = f"""
===================================================
🔥 [ALERT ENGINE] Notificação Oficial Acionada!
📦 Produto: {product_name}
🎯 Meta Assinada: R$ {target_price:.2f} | Encontrado agora por: R$ {current_price:.2f}
🧠 Rating da IA: {recommendation_score}/10.0
🤖 Veredito do Consultor Sênior: {ai_verdict}
===================================================
    """
    
    if webhook_url:
        try:
            # Em Prod, não segurar o worker mais que 5 segundos no HTTP POST
            httpx.post(webhook_url, json=payload, timeout=5.0)
            logger.info("📡 Push Webhook despachado com sucesso!")
        except Exception as e:
            logger.error(f"Erro ao conectar no Webhook real: {e}")
    else:
        # Modo Teste / Terminal
        logger.info(log_message)
