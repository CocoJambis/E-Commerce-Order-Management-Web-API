from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from App.models import OrderResponse, OrderArt, ArticoliOrdinati
from App.db import get_session
from App.crud import OrderRepository, get_current_active_user, ArticoloRepository
from App.models import User

router = APIRouter(prefix="/ordini", tags=["Ordini"])


# Crea ordine
@router.post("/create", response_model=OrderResponse)
async def create_order_cart(
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_active_user),
):
    return await OrderRepository.create_order(db=db, current_user=current_user)


# Crea ordine singolo articolo
@router.post("/{item_id}", response_model=OrderResponse)
async def create_order_single_item(
    item_id: int,
    quantita: int | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
):

    return await OrderRepository.create_order_article(
        db=db, current_user=current_user, articolo_id=item_id, quantita=quantita
    )


# Dettagli ordine
@router.get("/details/{order_id}", response_model=list[ArticoliOrdinati])
async def dettagli_ordine(
    order_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
):
    return await OrderRepository.dettagli_ordine(
        current_user=current_user, order_id=order_id, db=db
    )


# Lista ordini Utente
@router.get("/my_orders", response_model=list[OrderResponse])
async def get_my_orders(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
):

    return await OrderRepository.view_my_orders(current_user=current_user, db=db)


# Rimuovi ordine
@router.delete("/delete/{ordine_id}")
async def delete_order(
    ordine_id: int,
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_active_user),
):
    return await OrderRepository.delete_order_user(
        current_user=current_user, order_id=ordine_id, db=db
    )
