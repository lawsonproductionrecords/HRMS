from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import (
    employees, attendance, leaves, payroll,
    recruitment, performance, expenses, training
)


def create_app() -> FastAPI:
    app = FastAPI(
        title="HRMS API",
        version="1.0.0",
        description="HR Management System — FastAPI on Vercel + Supabase",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "https://*.vercel.app",
            # Add your custom domain here
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    PREFIX = "/api/v1"
    app.include_router(employees.router, prefix=PREFIX)
    app.include_router(attendance.router, prefix=PREFIX)
    app.include_router(leaves.router, prefix=PREFIX)
    app.include_router(payroll.router, prefix=PREFIX)
    app.include_router(recruitment.router, prefix=PREFIX)
    app.include_router(performance.router, prefix=PREFIX)
    app.include_router(expenses.router, prefix=PREFIX)
    app.include_router(training.router, prefix=PREFIX)

    @app.get("/api/health")
    async def health():
        return {"status": "ok", "service": "HRMS"}

    return app
