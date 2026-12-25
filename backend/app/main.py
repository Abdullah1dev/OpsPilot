from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.features.auth.router import router as auth_router
from app.features.inventory.router import router as inventory_router
from app.features.products.router import router as products_router
from app.features.ai.router import router as ai_router
from app.features.google_integration.router import (
    router as google_integration_router,
)
from app.features.supplier_intelligence.router import (
    router as supplier_intelligence_router,
)


app = FastAPI(
    title=settings.app_name,
    description="AI Operations Platform for Wholesale & Distribution",
    version="0.1.0",
)


@app.exception_handler(PermissionError)
async def permission_error_handler(
    request: Request,
    exc: PermissionError,
):
    return JSONResponse(
        status_code=403,
        content={"detail": str(exc)},
    )


app.include_router(auth_router)
app.include_router(inventory_router)
app.include_router(products_router)
app.include_router(ai_router)
app.include_router(google_integration_router)
app.include_router(supplier_intelligence_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "environment": settings.environment,
    }