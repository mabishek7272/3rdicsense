from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import uvicorn

from app.config import settings
from app.database import connect_to_mongo, close_mongo_connection
from app.routers import (
    auth_router, customers_router, devices_router, alerts_router, 
    subscriptions_router, dashboard_router, resellers_router, usecases_router
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    yield
    # Shutdown
    await close_mongo_connection()

# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Customer Relationship Management system for Csense AI surveillance platform",
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

# Include routers
app.include_router(auth_router)
app.include_router(customers_router)
app.include_router(devices_router)
app.include_router(alerts_router)
app.include_router(subscriptions_router)
app.include_router(dashboard_router)
app.include_router(resellers_router)
app.include_router(usecases_router)

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Welcome to Csense CRM API",
        "version": settings.version,
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "environment": settings.environment,
        "version": settings.version
    }



if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=settings.debug,
        log_level="debug" if settings.debug else "info"
    )
