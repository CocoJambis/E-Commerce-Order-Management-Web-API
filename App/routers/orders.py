from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from App.models import OrderResponse, ArticoliOrdinati
from App.db import get_session, get_redis
from App.crud import OrderRepository, get_current_active_user, RedisRepository
from App.models import User
from App.celery import send_order_confirmation_email
import redis.asyncio as redis
import asyncio

router = APIRouter(prefix="/ordini", tags=["Ordini"])


# Crea ordine dal carrello
@router.post("/create", response_model=OrderResponse)
async def create_order_cart(
    indirizzo: str,
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_active_user),
    r: redis.Redis = Depends(get_redis),
):

    order, articoli_id, order_items_data = await OrderRepository.create_order(
        indirizzo=indirizzo, db=db, current_user=current_user
    )

    await r.delete(
        f"cart:{current_user.id}",
        f"orders:{current_user.id}",
    )

    await RedisRepository.remove_items_from_cache(r, articoli_id)

    await asyncio.to_thread(
        send_order_confirmation_email.delay,
        user_email=current_user.email,
        order_id=order.id,
        total_amount=order.total,
        items=order_items_data,
    )

    return order


# Crea ordine singolo articolo
@router.post("/{item_id}", response_model=OrderResponse)
async def create_order_single_item(
    indirizzo: str,
    item_id: int,
    quantita: int | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    order, order_item_data = await OrderRepository.create_order_article(
        db=db,
        current_user=current_user,
        articolo_id=item_id,
        quantita=quantita,
        indirizzo=indirizzo,
    )

    await asyncio.to_thread(
        send_order_confirmation_email.delay,
        user_email=current_user.email,
        order_id=order.id,
        total_amount=order.total,
        items=order_item_data,
    )

    await r.delete(f"orders:{current_user.id}")
    await RedisRepository.remove_from_cache(r, item_id)

    return order


# Dettagli ordine
@router.get("/details/{order_id}", response_model=list[ArticoliOrdinati])
async def dettagli_ordine(
    order_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    cache_key = f"order:details:{current_user.id}:{order_id}"

    cached = await RedisRepository.get_list_from_cache(r, cache_key, ArticoliOrdinati)
    if cached is not None:
        return cached

    dettagli = await OrderRepository.dettagli_ordine(
        current_user=current_user,
        order_id=order_id,
        db=db,
    )

    dettagli_schema = [ArticoliOrdinati.model_validate(item) for item in dettagli]

    await RedisRepository.save_list_to_cache(r, cache_key, dettagli_schema)

    return dettagli_schema


# Lista ordini Utente
@router.get("/my_orders", response_model=list[OrderResponse])
async def get_my_orders(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    cache_key = f"orders:{current_user.id}"

    cached = await RedisRepository.get_list_from_cache(r, cache_key, OrderResponse)
    if cached is not None:
        return cached

    ordini = await OrderRepository.view_my_orders(current_user=current_user, db=db)
    ordini_schema = [OrderResponse.model_validate(item) for item in ordini]

    await RedisRepository.save_list_to_cache(r, cache_key, ordini_schema)
    return ordini_schema


# Rimuovi ordine
@router.delete("/delete/{ordine_id}")
async def delete_order(
    ordine_id: int,
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_active_user),
    r: redis.Redis = Depends(get_redis),
):

    risultato, articoli_id = await OrderRepository.delete_order_user(
        current_user=current_user, order_id=ordine_id, db=db
    )

    await r.delete(
        f"orders:{current_user.id}",
        f"order:details:{current_user.id}:{ordine_id}",
    )

    await RedisRepository.remove_items_from_cache(r, articoli_id)

    return {"message": risultato}
