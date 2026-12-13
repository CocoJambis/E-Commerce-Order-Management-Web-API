from fastapi import FastAPI
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn

from App.config import settings
from App.routers import users, orders, articles, admin, seller, cart
from App.models import Base
from App.db import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Avvio: Crea le tabelle se non esistono ---
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # --- Spegnimento: (Vuoto) ---


app = FastAPI(
    title="E-Commerce Order Management API",
    description="API enterprise per la gestione di utenti, prodotti e ordini con transazioni atomiche.",
    version=settings.version,
    lifespan=lifespan,
)

STATIC_DIR = Path("static")
STATIC_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/", tags=["Root"])
async def home():
    return {"message": "Welcome to the E-Commerce API!"}


app.mount("/static", StaticFiles(directory="static"), name="static")

# Routers
app.include_router(users.router)
app.include_router(articles.router)
app.include_router(orders.router)
app.include_router(admin.router)
app.include_router(seller.router)
app.include_router(cart.router)

if __name__ == "__main__":
    # python -m aiosmtpd -n -l localhost:1025 (Avvio mailpit windows)
    # celery -A App.celery.celery_app worker --loglevel=info --pool=solo (Avvio celery worker windows)
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
