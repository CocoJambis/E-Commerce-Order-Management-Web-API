from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from App.db import get_session, get_redis
from App.models import User, OrderArt, ArticoloCart, CartOut
from App.crud import get_current_active_user, CartRepository, RedisRepository
import redis.asyncio as redis

router = APIRouter(prefix="/cart", tags=["Cart"])


# Aggiungi al carrello
@router.post("/items", response_model=ArticoloCart)
async def add_to_cart(
    payload: OrderArt,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):
    item = await CartRepository.add_to_cart(
        payload=payload, current_user=current_user, db=db
    )

    await RedisRepository.clear_cache(r, f"cart:{current_user.id}")
    return item


# Carrello utente
@router.get("/my_cart", response_model=CartOut)
async def view_cart(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    cache_key = f"cart:{current_user.id}"

    cached_cart = await r.get(cache_key)
    if cached_cart:
        return CartOut.model_validate_json(cached_cart)

    cart = await CartRepository.view_cart(current_user, db)
    cart_schema = CartOut.model_validate(cart)

    await r.setex(cache_key, 300, cart_schema.model_dump_json())

    return cart_schema


# Svuota carrello utente
@router.put("/empty")
async def empty_cart(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):
    
    result = await CartRepository.empty_cart(current_user, db)
    await RedisRepository.clear_cache(r, f"cart:{current_user.id}")
    return result


# Rimuovi quantità dal carrello
@router.put("/{item_id}", response_model=CartOut)
async def remove_quantity_from_product(
    item_id: int,
    quantity: int | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    updated_cart = await CartRepository.remove_item_from_cart(
        db=db,
        item_id=item_id,
        current_user=current_user,
        quantity=quantity,
    )

    cart_schema = CartOut.model_validate(updated_cart)

    await r.setex(f"cart:{current_user.id}", 300, cart_schema.model_dump_json())

    return cart_schema
