from fastapi import APIRouter, Depends, File, UploadFile
from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from App.db import get_session, get_redis
from App.models import (
    ArticoloResponse,
    ArticoloCreate,
    ModificaPrezzoArticolo,
    ModificaGiacenzaArticolo,
    UserResponse,
    OrderResponse,
    ArticoliOrdinati,
    User,
)
from App.crud import (
    get_current_admin_user,
    ArticoloRepository,
    UserRepository,
    OrderRepository,
    RedisRepository,
    ImageRepository,
)
import redis.asyncio as redis


router = APIRouter(
    prefix="/admin", tags=["Admin"], dependencies=[Depends(get_current_admin_user)]
)

# ---------------------ARTICOLI--------------------------


# Crea articolo
@router.post("/articolo", response_model=ArticoloResponse)
async def crea_articolo(
    articolo: Annotated[ArticoloCreate, File()],
    immagine: UploadFile | None = File(None),
    current_user: User = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):
    img_url = None
    if immagine and immagine.filename:
        img_url = await ImageRepository.salva_immagine(
            file=immagine, sottocartella="articoli"
        )

    try:
        articolo = await ArticoloRepository.create_articolo(
            current_user=current_user, db=db, articolo=articolo, img_url=img_url
        )

        articolo_schema = ArticoloResponse.model_validate(articolo)

        await RedisRepository.upsert_in_cache(r, articolo.id, articolo_schema)
        return articolo

    except Exception as e:
        if img_url:
            await ImageRepository.elimina_immagine(img_url)
        raise e


# Modifica prezzo articolo
@router.put("/{articolo_id}", response_model=ArticoloResponse)
async def modifica_prezzo_articolo(
    nuovo_prezzo: ModificaPrezzoArticolo,
    articolo_id: int,
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):
    articolo_aggiornato = await ArticoloRepository.prezzo_articolo(
        nuovo_prezzo=nuovo_prezzo, articolo_id=articolo_id, db=db
    )

    articolo_schema = ArticoloResponse.model_validate(articolo_aggiornato)
    await RedisRepository.upsert_in_cache(r, articolo_schema.id, articolo_schema)
    return articolo_schema


# Aggiungi quantità articolo
@router.put("/aggiungigiacenza/{articolo_id}", response_model=ArticoloResponse)
async def aggiungi_quantità(
    nuova_quantità: ModificaGiacenzaArticolo,
    articolo_id: int,
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):
    articolo_aggiornato = await ArticoloRepository.modifica_giacenza(
        articolo_id=articolo_id, nuova_giacenza=nuova_quantità, db=db
    )

    articolo_schema = ArticoloResponse.model_validate(articolo_aggiornato)
    await RedisRepository.upsert_in_cache(r, articolo_schema.id, articolo_schema)
    return articolo_schema


# Elimina articolo
@router.delete("/articolo/{articolo_id}")
async def delete_articolo(
    articolo_id: int,
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    risultato = await ArticoloRepository.delete_articolo(articolo_id=articolo_id, db=db)
    await RedisRepository.remove_from_cache(r, articolo_id)
    return risultato


# ---------------------USERS--------------------------


# Lista tutti gli utenti
@router.get("/users", response_model=list[UserResponse])
async def all_users(
    r: redis.Redis = Depends(get_redis), db: AsyncSession = Depends(get_session)
):

    cached = await RedisRepository.get_hash_list(r, "users", UserResponse)

    if cached is not None:
        return cached

    users = await UserRepository.user_list(db)
    users_schema = [UserResponse.model_validate(user) for user in users]

    await RedisRepository.save_hash_list(r, "users", users_schema)

    return users


# Elimina utente
@router.delete("/user/{user_id}")
async def delete_user(
    user_id: int, 
    db: AsyncSession = Depends(get_session), 
    r: redis.Redis = Depends(get_redis)):

    result =  await UserRepository.delete_user(user_id=user_id, db=db)
    await RedisRepository.remove_from_cache(r, user_id, "users")
    return result

# ---------------------ORDERS--------------------------


# Tutti gli ordini
@router.get("/orders", response_model=list[OrderResponse])
async def all_orders(db: AsyncSession = Depends(get_session)):
    return await OrderRepository.all_orders(db=db)


# Lista articoli ordinati in un ordine
@router.get("/articoliordinati/{order_id}", response_model=list[ArticoliOrdinati])
async def lista_articoli_ordinati(
    order_id: int, db: AsyncSession = Depends(get_session)
):
    return await ArticoloRepository.lista_articoli_ordinati_by_order_id(
        order_id=order_id, db=db
    )


# Elimina ordine
@router.delete("/orders/{order_id}")
async def delete_order(
    order_id: int,
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    ordine_eliminato, articoli_id = await OrderRepository.delete_order_admin(
        order_id=order_id, db=db
    )

    await RedisRepository.remove_items_from_cache(r, articoli_id)

    return {"message": ordine_eliminato}
