from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.tasks import scrape_product_task
from src.db.session import get_db
from src.db.models import Product

router = APIRouter()

class MonitorRequest(BaseModel):
    url: str

@router.post("/monitor/")
def trigger_monitoring(payload: MonitorRequest):
    """
    Despacha a URL informada para o Scraper Worker via Celery.
    O processamento do Bypass e IA ocorre no container assíncrono isolado.
    """
    task = scrape_product_task.delay(payload.url)
    return {"message": "Task queued successfully", "task_id": str(task.id)}

@router.get("/products/latest")
def get_latest_products(db: Session = Depends(get_db)):
    """
    Retorna os últimos produtos monitorados e normalizados na base.
    """
    products = db.query(Product).order_by(Product.id.desc()).limit(10).all()
    res = [{"id": str(p.id), "normalized_name": p.normalized_name, "brand": p.brand} for p in products]
    return {"data": res}

class AlertRequest(BaseModel):
    product_id: str
    target_price: float

@router.post("/alerts/")
def create_alert(payload: AlertRequest, db: Session = Depends(get_db)):
    """Cria uma regra (Meta de Preço) que despertará a Notificação com o Consultor IA."""
    from src.db.models import Alert
    import uuid
    alert = Alert(
        product_id=uuid.UUID(payload.product_id),
        target_price=payload.target_price
    )
    db.add(alert)
    db.commit()
    return {"message": "Alerta e Consultoria ativados!", "alert_id": str(alert.id)}
