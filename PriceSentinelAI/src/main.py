from fastapi import FastAPI
from src.api.routes import router as monitor_router

app = FastAPI(
    title="PriceSentinel AI API",
    description="Engine de Monitoramento Inteligente e Burlador de WAF focado em Preços",
    version="1.0.0"
)

app.include_router(monitor_router, prefix="/api/v1")

@app.get("/")
def root():
    return {"message": "PriceSentinel API Online", "docs": "/docs"}
