from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from App.db import get_session, get_redis
from App.models import ArticoloResponse
from App.crud import ArticoloRepository, RedisRepository
import redis.asyncio as redis
from pydantic import TypeAdapter

router = APIRouter(prefix="/articoli", tags=["Articoli"])

articoli_list_adapter = TypeAdapter(list[ArticoloResponse])


# Lista articoli
@router.get("", response_model=list[ArticoloResponse])
async def lista_articoli(
    db: AsyncSession = Depends(get_session), r: redis.Redis = Depends(get_redis)
):

    cached = await RedisRepository.get_hash_list(r, "articoli", ArticoloResponse)
    if cached is not None:
        return cached
    articoli = await ArticoloRepository.all_articoli(db)
    articoli_schema = [ArticoloResponse.model_validate(item) for item in articoli]

    await RedisRepository.save_hash_list(r, "articoli", articoli_schema)
    return articoli_schema


# Cerca articoli by categoria o nome
@router.get("/search", response_model=list[ArticoloResponse])
async def find_articolo(
    category: str | None = Query(None, description="Filtra per categoria scelta"),
    nome: str | None = Query(None, description="Cerca per nome (anche parziale)"),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    articoli = await RedisRepository.get_hash_list(r, "articoli", ArticoloResponse)

    if articoli is None:
        tutti_articoli = await ArticoloRepository.all_articoli(db)
        articoli = [ArticoloResponse.model_validate(item) for item in tutti_articoli]
        await RedisRepository.save_hash_list(r, "articoli", articoli)

    if category:
        cat_clean = category.strip().lower()
        articoli = [
           a for a in articoli if cat_clean in a.category.lower()
        ]

    if nome:
        nome_clean = nome.strip().lower()
        articoli = [a for a in articoli if nome_clean in a.name.lower()]

    return articoli
