from fastapi import APIRouter, Depends, UploadFile, File, Form
from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from App.db import get_session, get_redis
from App.models import (
    ArticoloResponse,
    ArticoloCreate,
    User,
    UserResponse,
    UserCreate,
    ModificaPrezzoArticolo,
)
from App.crud import (
    get_current_seller_user,
    ArticoloRepository,
    UserRepository,
    RedisRepository,
    ImageRepository,
)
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
    articolo: Annotated[ArticoloCreate, Form()],
    immagine: UploadFile | None = File(None),
    current_user: User = Depends(get_current_seller_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):
    img_url = None
    if immagine and immagine.filename:
        img_url = await ImageRepository.salva_immagine(
            file=immagine, sottocartella="articoli"
        )

    try:
        nuovo_articolo = await ArticoloRepository.create_articolo(
            current_user=current_user, db=db, articolo=articolo, img_url=img_url
        )
        articolo_schema = ArticoloResponse.model_validate(nuovo_articolo)

        await RedisRepository.upsert_in_cache(r, articolo_schema.id, articolo_schema)
        return articolo_schema

    except Exception as e:
        if img_url:
            await ImageRepository.elimina_immagine(img_url)
        raise e


# Lista articoli in vendita
@router.get("/articles", response_model=list[ArticoloResponse])
async def get_selled_articles(
    current_user: User = Depends(get_current_seller_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    articoli = await RedisRepository.get_hash_list(r, "articoli", ArticoloResponse)
    if articoli is None:
        all_items = await ArticoloRepository.all_articoli(db)
        articoli = [ArticoloResponse.model_validate(item) for item in all_items]
        await RedisRepository.save_hash_list(r, "articoli", articoli)

    return [a for a in articoli if a.seller_id == current_user.id]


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

    await RedisRepository.upsert_in_cache(r, articolo_schema.id, articolo_schema)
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

    await RedisRepository.remove_from_cache(r, articolo_id)
    return risultato
