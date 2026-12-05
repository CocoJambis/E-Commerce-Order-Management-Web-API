from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from App.db import get_session, get_redis, remove_from_cache, upsert_in_cache
from App.models import (
    ArticoloResponse,
    ArticoloCreate,
    User,
    UserResponse,
    UserCreate,
    ModificaPrezzoArticolo,
)
from App.crud import get_current_seller_user, ArticoloRepository, UserRepository
import redis.asyncio as redis


router = APIRouter(prefix="/seller", tags=["Seller"])


# Registra Seller
@router.post("/register/seller", response_model=UserResponse)
async def create_user_seller(
    new_user: UserCreate, db: AsyncSession = Depends(get_session)
):
    return await UserRepository.create_seller(db=db, new_user=new_user)


# Sell Article
@router.post("/sell", response_model=ArticoloResponse)
async def sell_article(
    articolo: ArticoloCreate,
    current_user: User = Depends(get_current_seller_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):
    nuovo_articolo = await ArticoloRepository.create_articolo(
        current_user=current_user, db=db, articolo=articolo
    )
    articolo_schema = ArticoloResponse.model_validate(nuovo_articolo)

    await upsert_in_cache(r, articolo_schema.id, articolo_schema)
    return articolo_schema


# Lista articoli in vendita
@router.get("/articles", response_model=list[ArticoloResponse])
async def get_selled_articles(
    current_user: User = Depends(get_current_seller_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    hash_key = "articoli"

    cached_items = await r.hvals(hash_key)
    if cached_items:
        articoli = [ArticoloResponse.model_validate_json(item) for item in cached_items]
        return [a for a in articoli if a.seller_id == current_user.id]

    all_items = await ArticoloRepository.all_articoli(db)
    if not all_items:
        return []

    articoli_schema = [ArticoloResponse.model_validate(item) for item in all_items]
    mapping = {str(art.id): art.model_dump_json() for art in articoli_schema}
    await r.hset(hash_key, ìmapping=mapping)
    await r.expire(hash_key, 300)

    return [a for a in articoli_schema if a.seller_id == current_user.id]


# Modifica prezzo articolo in vendita
@router.put("/articles/price/{articolo_id}", response_model=ArticoloResponse)
async def change_price(
    articolo_id: int,
    nuovo_prezzo: ModificaPrezzoArticolo,
    current_user: User = Depends(get_current_seller_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    risultato = await ArticoloRepository.change_price_seller(
        current_user=current_user,
        articolo_id=articolo_id,
        nuovo_prezzo=nuovo_prezzo,
        db=db,
    )

    articolo_schema = ArticoloResponse.model_validate(risultato)

    await upsert_in_cache(r, articolo_schema.id, articolo_schema)
    return articolo_schema


# Elimina articolo in vendita
@router.delete("/articles/{articolo_id}")
async def delete_article(
    articolo_id: int,
    current_user: User = Depends(get_current_seller_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    risultato = await ArticoloRepository.delete_articolo_seller(
        articolo_id=articolo_id, current_user=current_user, db=db
    )

    await remove_from_cache(r, articolo_id)
    return risultato
