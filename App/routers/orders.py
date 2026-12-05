from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from App.models import OrderResponse, OrderArt, ArticoliOrdinati
from App.db import get_session, get_redis
from App.crud import OrderRepository, get_current_active_user, ArticoloRepository
from App.models import User
from pydantic import TypeAdapter
import redis.asyncio as redis
import json

router = APIRouter(prefix="/ordini", tags=["Ordini"])


# Crea ordine dal carrello
@router.post("/create", response_model=OrderResponse)
async def create_order_cart(
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_active_user),
    r: redis.Redis = Depends(get_redis),
):
    
    order = await OrderRepository.create_order(db=db, current_user=current_user)

    await r.delete(
        f"cart:{current_user.id}",
        f"orders:{current_user.id}",
    )

    return order


# Crea ordine singolo articolo
@router.post("/{item_id}", response_model=OrderResponse)
async def create_order_single_item(
    item_id: int,
    quantita: int | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    order = await OrderRepository.create_order_article(
        db=db, current_user=current_user, articolo_id=item_id, quantita=quantita
    )

    await r.delete(f"orders:{current_user.id}")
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

    cached_data = await r.get(cache_key)
    if cached_data:
        return [ArticoliOrdinati.model_validate_json(item) for item in json.loads(cached_data)]

    dettagli = await OrderRepository.dettagli_ordine(
        current_user=current_user, order_id= order_id, db= db,
    )

    dettagli_schema = [ArticoliOrdinati.model_validate(item) for item in dettagli]

    await r.setex(
        cache_key,
        300,
        json.dumps([item.model_dump_json() for item in dettagli_schema])
    )

    return dettagli_schema


# Lista ordini Utente
@router.get("/my_orders", response_model=list[OrderResponse])
async def get_my_orders(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

   cache_key = f"orders:{current_user.id}"

   cached_data = await r.get(cache_key)
   if cached_data:
       return [OrderResponse.model_validate_json(item) for item in json.loads(cached_data)]

   ordini = await OrderRepository.view_my_orders(current_user=current_user, db=db)
   ordini_schema = [OrderResponse.model_validate(item) for item in ordini]

   await r.setex(
       cache_key,
       300,
       json.dumps([item.model_dump_json() for item in ordini_schema])
   )

   return ordini_schema


# Rimuovi ordine
@router.delete("/delete/{ordine_id}")
async def delete_order(
    ordine_id: int,
    db: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_active_user),
    r: redis.Redis = Depends(get_redis),
):

    risultato = await OrderRepository.delete_order_user(
        current_user=current_user, order_id=ordine_id, db=db
    )

    await r.delete(
        f"orders:{current_user.id}",
        f"order:details:{current_user.id}:{ordine_id}",
    )

    return risultato


