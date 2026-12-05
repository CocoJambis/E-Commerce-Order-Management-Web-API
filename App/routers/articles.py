from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from App.db import get_session, get_redis
from App.models import ArticoloResponse
from App.crud import ArticoloRepository
import redis.asyncio as redis
from pydantic import TypeAdapter

router = APIRouter(prefix="/articoli", tags=["Articoli"])

articoli_list_adapter = TypeAdapter(list[ArticoloResponse])


# Lista articoli
@router.get("", response_model=list[ArticoloResponse])
async def lista_articoli(
    db: AsyncSession = Depends(get_session), r: redis.Redis = Depends(get_redis)
):

    hash_key = "articoli"

    cached_items = await r.hvals(hash_key)
    if cached_items:
        return [ArticoloResponse.model_validate_json(item) for item in cached_items]

    articoli = await ArticoloRepository.all_articoli(db)

    if not articoli:
        return []

    mapping = {
        str(art.id): ArticoloResponse.model_validate(art).model_dump_json()
        for art in articoli
    }
    await r.hset(hash_key, mapping=mapping)
    await r.expire(hash_key, 300)

    return articoli


# Cerca articoli by categoria o nome
@router.get("/search", response_model=list[ArticoloResponse])
async def find_articolo(
    category: str | None = Query(None, description="Filtra per categoria scelta"),
    nome: str | None = Query(None, description="Cerca per nome (anche parziale)"),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    hash_key = "articoli"

    cached_items = await r.hvals(hash_key)
    if cached_items:
        articoli = [ArticoloResponse.model_validate_json(item) for item in cached_items]

        if category:
            articoli = [
                a for a in articoli if a.category.lower() == category.strip().lower()
            ]

        if nome:
            articoli = [a for a in articoli if nome.strip().lower() in a.name.lower()]

        return articoli

    tutti_articoli = await ArticoloRepository.all_articoli(db)
    if not tutti_articoli:
        return []

    articoli_schema = [ArticoloResponse.model_validate(art) for art in tutti_articoli]

    mapping = {str(art.id): art.model_dump_json() for art in articoli_schema}
    await r.hset(hash_key, mapping=mapping)
    await r.expire(hash_key, 300)

    return tutti_articoli
