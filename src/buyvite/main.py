"""FastAPI application entry point."""

from fastapi import FastAPI

app = FastAPI(
    title="BuyVite API",
    version="0.1.0",
    description="Sandbox-first checkout and payment access API. No live money movement.",
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "simulation"}


@app.get("/", tags=["system"])
def root() -> dict[str, str]:
    return {"service": "BuyVite API", "docs": "/docs", "mode": "simulation"}
