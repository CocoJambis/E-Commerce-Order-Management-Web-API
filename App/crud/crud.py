from datetime import timedelta
from fastapi import Depends, HTTPException, UploadFile, status
from pathlib import Path
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import TypeVar
from App.auth import (
    OAuth2PasswordRequestForm,
    create_access_token,
    get_pwd_hash,
    oauth2_scheme,
    verify_pwd,
    verify_token,
)
from App.config import settings
from App.db import get_session
from App.models import (
    Articolo,
    ArticoloCreate,
    ModificaGiacenzaArticolo,
    ModificaPrezzoArticolo,
    Order,
    OrderArt,
    OrderArticolo,
    TokenData,
    User,
    UserCreate,
    Cart,
    CartItem,
    TokenPair,
)
import redis.asyncio as redis
import json
import uuid

T = TypeVar("T", bound=BaseModel)


# Get user token
async def get_current_user(
    token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_session)
) -> User:

    token_data = verify_token(token)
    result = await db.execute(select(User).filter(User.email == token_data.email))
    user = result.scalars().one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Utente {user.email} non esistente",
        )
    return user


# Utente attivo
async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User inattivo"
        )
    return current_user


# Seller
async def get_current_seller_user(
    current_user: User = Depends(get_current_active_user),
) -> User:
    if current_user.role not in ["Seller", "Admin"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Non hai i permessi per accedere a questa pagina",
        )

    return current_user


# Admin
async def get_current_admin_user(
    current_user: User = Depends(get_current_active_user),
) -> User:
    if current_user.role != "Admin":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Non hai i permessi per accedere a questa pagina",
        )

    return current_user


# Login per Token
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm, db: AsyncSession
) -> TokenPair:
    result = await db.execute(select(User).filter(User.email == form_data.username))
    user = result.scalars().one_or_none()

    if not user or not await verify_pwd(form_data.password, user.hashed_pwd):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username o password errati!",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User Inattivo"
        )

    access_token_expires = timedelta(minutes=settings.token_expires)
    access_token = await create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    refresh_token = await create_access_token(
        data={"sub": user.email},
        token_type="refresh",
        expires_delta=timedelta(days=7),
    )
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


# Check se l'utente è il proprietario dell'ordine in base a order_id -> True/False
async def check_users_orders(user: User, order_id: int, db: AsyncSession) -> bool:
    result = await db.execute(
        select(Order).filter(Order.id == order_id, Order.user_id == user.id)
    )
    order = result.scalars().one_or_none()
    return order is not None


# Reset giacenze articoli ordinati
async def reset_giacenze(order_id: int, db: AsyncSession) -> None:

    stmt = (
        select(Order)
        .options(
            selectinload(Order.dettagli_articoli).selectinload(OrderArticolo.articolo)
        )
        .where(Order.id == order_id)
    )
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ordine con id {order_id} non trovato",
        )

    dettagli_articolo = [item for item in order.dettagli_articoli]

    for dettaglio in dettagli_articolo:
        articolo = dettaglio.articolo
        articolo.quantità += dettaglio.quantità_ordinata

    await db.commit()


class UserRepository:
    # Crea Utente
    @staticmethod
    async def create_user(db: AsyncSession, new_user: UserCreate) -> User:

        result = await db.execute(select(User).filter(User.email == new_user.email))
        user_exists = result.scalars().one_or_none()

        if user_exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{new_user.email} già esistente",
            )

        hashed_password = await get_pwd_hash(new_user.password)

        user = User(
            first_name=new_user.first_name,
            last_name=new_user.last_name,
            email=new_user.email,
            hashed_pwd=hashed_password,
        )

        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    # Crea Utente Seller
    @staticmethod
    async def create_seller(db: AsyncSession, new_user: UserCreate) -> User:
        result = await db.execute(select(User).filter(User.email == new_user.email))
        user_exists = result.scalars().one_or_none()

        if user_exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{new_user.email} già esistente",
            )

        hashed_password = await get_pwd_hash(new_user.password)

        user = User(
            first_name=new_user.first_name,
            last_name=new_user.last_name,
            email=new_user.email,
            hashed_pwd=hashed_password,
            role="Seller",
        )

        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    # Tutti gli utenti
    @staticmethod
    async def user_list(db: AsyncSession) -> list[User]:
        result = await db.execute(select(User))
        return list(result.scalars().all())

    # Elimina User
    @staticmethod
    async def delete_user(user_id: int, db: AsyncSession) -> str:
        result = await db.execute(select(User).filter(User.id == user_id))
        user_exists = result.scalars().one_or_none()

        if not user_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User con id : {user_id} non esistente nel database!",
            )

        await db.delete(user_exists)
        await db.commit()
        return f"User con id : {user_id} eliminato dal database!"


class ArticoloRepository:
    # Crea Articolo
    @staticmethod
    async def create_articolo(
        current_user: User,
        db: AsyncSession,
        articolo: ArticoloCreate,
        img_url: str | None = None,
    ) -> Articolo:

        result = await db.execute(
            select(Articolo).where(Articolo.name == articolo.name)
        )
        articolo_exists = result.scalars().one_or_none()

        if articolo_exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{articolo.name} già esistente!",
            )

        if articolo.quantità <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Quantità : {articolo.quantità} non valida",
            )

        if articolo.prezzo <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Prezzo: {articolo.prezzo} non valido",
            )

        nuovo_articolo = Articolo(
            name=articolo.name,
            desc=articolo.desc,
            prezzo=articolo.prezzo,
            quantità=articolo.quantità,
            seller_id=current_user.id,
            category=articolo.category,
            seller_name=current_user.first_name,
            img_url=img_url,
        )

        db.add(nuovo_articolo)
        await db.commit()
        await db.refresh(nuovo_articolo)

        return nuovo_articolo

    # Lista articoli in vendita
    @staticmethod
    async def get_articles_selled(
        current_user: User, db: AsyncSession
    ) -> list[Articolo]:

        result = await db.execute(
            select(Articolo).where(Articolo.seller_id == current_user.id)
        )
        articoli = result.scalars().all()

        return articoli

    # Tutti gli articoli
    @staticmethod
    async def all_articoli(db: AsyncSession) -> list[Articolo]:
        result = await db.execute(select(Articolo))
        return list(result.scalars().all())

    # lista articoli ordinati in base all'id ordine
    @staticmethod
    async def lista_articoli_ordinati_by_order_id(
        order_id: int, db: AsyncSession
    ) -> list[OrderArticolo]:

        stmt = (
            select(Order)
            .options(selectinload(Order.dettagli_articoli))
            .where(Order.id == order_id)
        )
        result = await db.execute(stmt)
        order_exists = result.scalar_one_or_none()

        if not order_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Ordine con id : {order_id} inesistente!",
            )

        return order_exists.dettagli_articoli

    # Elimina articolo Admin
    @staticmethod
    async def delete_articolo(articolo_id: int, db: AsyncSession) -> str:
        result = await db.execute(select(Articolo).filter(Articolo.id == articolo_id))
        articolo_exists = result.scalars().one_or_none()

        if not articolo_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Articolo con id : {articolo_id} non esistente nel database!",
            )

        img_url = articolo_exists.img_url

        await db.delete(articolo_exists)
        await db.commit()

        if img_url:
            await ImageRepository.elimina_immagine(img_url)

        return f"Articolo con id : {articolo_id} eliminato dal database!"

    # Elimina articolo seller
    @staticmethod
    async def delete_articolo_seller(
        articolo_id: int, current_user: User, db: AsyncSession
    ) -> str:

        articoli = await ArticoloRepository.get_articles_selled(
            current_user=current_user, db=db
        )

        if not articoli:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Non hai nessun articolo in vendita",
            )

        articolo_da_eliminare = next(
            (articolo for articolo in articoli if articolo.id == articolo_id), None
        )

        if not articolo_da_eliminare:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Articolo non trovato o non hai i permessi per eliminarlo",
            )

        img_url = articolo_da_eliminare.img_url

        if img_url:
            await ImageRepository.elimina_immagine(img_url)

        await db.delete(articolo_da_eliminare)
        await db.commit()
        return f"Articolo con id {articolo_id} eliminato con successo dal database!"

    # Modifica prezzo articolo
    @staticmethod
    async def prezzo_articolo(
        nuovo_prezzo: ModificaPrezzoArticolo, articolo_id: int, db: AsyncSession
    ) -> None:
        result = await db.execute(select(Articolo).filter(Articolo.id == articolo_id))
        articolo_exists = result.scalars().one_or_none()

        if not articolo_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Articolo con id : {articolo_id} non trovato",
            )

        articolo_exists.prezzo = nuovo_prezzo.prezzo

        await db.commit()
        await db.refresh(articolo_exists)
        return articolo_exists

    # Aggiungi quantità disponibile
    @staticmethod
    async def modifica_giacenza(
        articolo_id: int, nuova_giacenza: ModificaGiacenzaArticolo, db: AsyncSession
    ) -> Articolo:
        result = await db.execute(select(Articolo).filter(Articolo.id == articolo_id))
        articolo_exists = result.scalars().one_or_none()

        if not articolo_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Articolo con id : {articolo_id} non trovato",
            )

        articolo_exists.quantità += nuova_giacenza.quantità
        await db.commit()
        await db.refresh(articolo_exists)
        return articolo_exists

    # Cerca articoli
    @staticmethod
    async def find_article(
        db: AsyncSession, category: str | None = None, nome: str | None = None
    ) -> list[Articolo]:

        query = select(Articolo)

        if category:
            query = query.where(Articolo.category == category)

        if nome:
            query = query.where(Articolo.name.ilike(f"%{nome}%"))

        result = await db.execute(query)
        articoli = result.scalars().all()

        return articoli

    # Cambia prezzo articolo in vendita
    @staticmethod
    async def change_price_seller(
        current_user: User,
        articolo_id: str,
        nuovo_prezzo: ModificaPrezzoArticolo,
        db: AsyncSession,
    ):

        stmt = select(Articolo).where(
            Articolo.seller_id == current_user.id, Articolo.id == articolo_id
        )
        result = await db.execute(stmt)
        articolo = result.scalar_one_or_none()

        if not articolo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Non hai nessun articolo in vendita",
            )

        if nuovo_prezzo.prezzo <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Prezzo inserito non valido",
            )

        if nuovo_prezzo.prezzo == articolo.prezzo:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Prezzo inserito non valido",
            )

        articolo.prezzo = nuovo_prezzo.prezzo

        await db.commit()
        return articolo


class OrderRepository:
    # Crea Ordine
    @staticmethod
    async def create_order(
        indirizzo: str, db: AsyncSession, current_user: User
    ) -> tuple[Order, list[dict]]:

        result_cart = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .where(Cart.user_id == current_user.id)
        )

        cart = result_cart.scalar_one_or_none()

        if not cart or len(cart.items) == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=f"Il tuo carrello è vuoto"
            )

        new_order = Order(user_id=current_user.id, indirizzo_spedizione=indirizzo)
        db.add(new_order)
        await db.flush()

        order_items_data: list[dict] = []
        articoli_id: list[int] = []

        for articolo in cart.items:
            prodotto = articolo.product

            if prodotto.quantità < articolo.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Quantità insufficente per {prodotto.name}",
                )

            prodotto.quantità -= articolo.quantity

            order_art = OrderArticolo(
                order_id=new_order.id,
                articolo_id=articolo.product.id,
                articolo_name=prodotto.name,
                quantità_ordinata=articolo.quantity,
            )

            db.add(order_art)

            articoli_id.append(articolo.product_id)
            order_items_data.append(
                {
                    "name": articolo.name,
                    "quantity": articolo.quantity,
                    "price": float(articolo.prezzo),
                }
            )

        new_order.total = cart.total_amount

        await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))

        await db.commit()
        await db.refresh(new_order)

        return new_order, order_items_data

    # Lista tutti gli ordini
    @staticmethod
    async def all_orders(db: AsyncSession) -> list[Order]:
        result = await db.execute(select(Order))
        return list(result.scalars().all())

    # Elimina ordine
    @staticmethod
    async def delete_order_admin(order_id: int, db: AsyncSession) -> tuple[str, int]:

        stmt = (
            select(Order)
            .options(
                selectinload(Order.dettagli_articoli).selectinload(
                    OrderArticolo.articolo
                )
            )
            .where(Order.id == order_id)
        )
        result = await db.execute(stmt)
        order = result.scalar_one_or_none()

        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Ordine con id : {order_id} non trovato",
            )

        # Ripristino magazzino
        await reset_giacenze(order_id, db)

        user_id = order.user_id

        await db.delete(order)
        await db.commit()
        return f"Ordine con id {order_id} eliminato!", user_id

    # Ordina singolo prodotto
    @staticmethod
    async def create_order_article(
        db: AsyncSession,
        current_user: User,
        indirizzo: str,
        articolo_id: int,
        quantita: int | None = None,
    ) -> tuple[Order, dict]:

        articolo = await db.get(Articolo, articolo_id)

        if not articolo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Articolo non esistente"
            )

        quantita_ordinata = quantita if quantita else 1

        if quantita_ordinata > articolo.quantità:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Giacenza disponibile per {articolo.name}: {articolo.quantità}",
            )

        new_order = Order(user_id=current_user.id, indirizzo_spedizione=indirizzo)

        order_item_data: list[dict] = []

        db.add(new_order)
        await db.flush()

        order_art = OrderArticolo(
            order_id=new_order.id,
            articolo_id=articolo.id,
            articolo_name=articolo.name,
            quantità_ordinata=quantita_ordinata,
        )

        order_item_data.append(
            {
                "name": articolo.name,
                "quantity": order_art.quantità_ordinata,
                "price": float(articolo.prezzo),
            }
        )

        articolo.quantità -= quantita_ordinata
        new_order.total += articolo.prezzo * quantita_ordinata

        db.add(order_art)

        await db.commit()
        await db.refresh(new_order)
        await db.refresh(articolo)

        return new_order, order_item_data

    # Visualizza ordini Utente
    @staticmethod
    async def view_my_orders(current_user: User, db: AsyncSession) -> list[Order]:

        result = await db.execute(select(Order).where(Order.user_id == current_user.id))
        orders = result.scalars().all()

        return orders

    # Elimina l'intero ordine lato utente
    @staticmethod
    async def delete_order_user(
        current_user: User, order_id: int, db: AsyncSession
    ) -> tuple[str]:

        if not await check_users_orders(user=current_user, order_id=order_id, db=db):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="ID non presente nei tuoi ordini o non hai nessun ordine attivo.",
            )

        stmt = (
            select(Order)
            .options(
                selectinload(Order.dettagli_articoli).selectinload(
                    OrderArticolo.articolo
                )
            )
            .where(Order.id == order_id)
        )
        result = await db.execute(stmt)
        ordine = result.scalars().one_or_none()

        if not ordine:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Ordine non trovato"
            )

        # Ripristino magazzino per ogni articolo presente nell'ordine
        await reset_giacenze(order_id, db)

        await db.delete(ordine)
        await db.commit()
        return f"Ordine con id {order_id} eliminato con successo"

    # Dettagli ordine
    @staticmethod
    async def dettagli_ordine(
        current_user: User, order_id: int, db: AsyncSession
    ) -> list[OrderArticolo]:

        if not await check_users_orders(user=current_user, order_id=order_id, db=db):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="ID non presente nei tuoi ordini o non hai nessun ordine attivo.",
            )

        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.dettagli_articoli))
        )

        result = await db.execute(stmt)
        order_exists = result.scalar_one_or_none()

        dettagli = order_exists.dettagli_articoli

        return list(dettagli)


class CartRepository:
    # Aggiungi al carrello payload -> OrderArt
    @staticmethod
    async def add_to_cart(
        payload: OrderArt, current_user: User, db: AsyncSession
    ) -> CartItem:

        product = await db.get(Articolo, payload.articolo_id)

        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Prodotto non trovato"
            )

        result = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .where(Cart.user_id == current_user.id)
        )
        carrello = result.scalar_one_or_none()

        if not carrello:
            carrello = Cart(user_id=current_user.id, user_email=current_user.email)

            db.add(carrello)
            await db.flush()
            riga_carrello = None

        else:
            riga_carrello = next(
                (item for item in carrello.items if item.product_id == product.id), None
            )

        nuova_quantita = (
            riga_carrello.quantity if riga_carrello else 0
        ) + payload.quantità

        if nuova_quantita > product.quantità:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Disponibilità insufficente. Massimo ordinabile: {product.quantità}",
            )

        if riga_carrello:
            riga_carrello.quantity = nuova_quantita
            riga_carrello.prezzo = product.prezzo
        else:
            riga_carrello = CartItem(
                cart_id=carrello.id,
                product_id=product.id,
                quantity=payload.quantità,
                prezzo=product.prezzo,
                product=product,
                name=product.name,
                seller_name=product.seller_name,
            )

            db.add(riga_carrello)

        await db.commit()
        return riga_carrello

    @staticmethod
    async def view_cart(current_user: User, db: AsyncSession) -> Cart:

        result = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .where(Cart.user_id == current_user.id)
        )
        carrello = result.scalar_one_or_none()

        if not carrello:
            carrello = Cart(user_id=current_user.id, user_email=current_user.email)

            db.add(carrello)
            await db.commit()
            await db.refresh(carrello, attribute_names=["items"])

        return carrello

    # Svuota carrello utente
    @staticmethod
    async def empty_cart(current_user: User, db: AsyncSession) -> dict[str]:

        stmt = select(Cart.id).where(Cart.user_id == current_user.id)
        result = await db.execute(stmt)
        cart_id = result.scalar_one_or_none()

        if not cart_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Carrello vuoto"
            )

        delete_stmt = (
            delete(CartItem).where(CartItem.cart_id == cart_id).returning(CartItem.id)
        )

        delete_result = await db.execute(delete_stmt)
        deleted_ids = delete_result.scalars().all()

        if not deleted_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Il tuo carrello è già vuoto",
            )

        await db.commit()
        return {"message": "Il tuo carrello è stato svuotato completamente"}

    # Rimuovi quantità articolo dal carrello
    @staticmethod
    async def remove_item_from_cart(
        db: AsyncSession, item_id: int, current_user: User, quantity: int | None = None
    ) -> Cart:

        cart_result = await db.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .where(Cart.user_id == current_user.id)
        )
        cart = cart_result.scalar_one_or_none()

        if not cart or not cart.items:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Il Tuo carrello è vuoto",
            )

        cart_item = next(
            (item for item in cart.items if item.product_id == item_id), None
        )

        if not cart_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Articolo selezionato non presente nel carrello",
            )

        qty_to_remove = quantity if quantity is not None else 1

        if qty_to_remove <= 0:
            raise HTTPException(
                status_code=400,
                detail="La quantità da rimuovere deve essere maggiore di 0",
            )

        if qty_to_remove > cart_item.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Impossibile togliere quantità maggiore",
            )

        if (cart_item.quantity - qty_to_remove) <= 0:
            await db.delete(cart_item)

        else:
            cart_item.quantity -= qty_to_remove

        cart_item.quantity -= qty_to_remove

        await db.commit()
        await db.refresh(cart)

        return cart


class RedisRepository:
    # Legge tutti gli elementi di un Hash e li converte nel modello Pydantic scelto
    @staticmethod
    async def get_hash_list(r: redis.Redis, key: str, model: type[T]) -> list[T]:

        cached_items = await r.hvals(key)
        if not cached_items:
            return None
        return [model.model_validate_json(item) for item in cached_items]

    # Salva una lista di modelli Pydantic dentro un Hash usando l'attributo `id` come chiave interna
    @staticmethod
    async def save_hash_list(
        r: redis.Redis,
        key: str,
        items: list[BaseModel],
        ttl: int | None = 300,
    ) -> None:
        if not items:
            return None

        mapping = {str(item.id): item.model_dump_json() for item in items}
        await r.hset(key, mapping=mapping)
        await r.expire(key, ttl)

    # Legge una lista di modelli Pydantic salvata con setex
    @staticmethod
    async def get_list_from_cache(
        r: redis.Redis, key: str, model: type[T]
    ) -> list[T] | None:

        cached_data = await r.get(key)
        if cached_data is None:
            return None
        return [model.model_validate_json(item) for item in json.loads(cached_data)]

    # Salva una lista di modelli Pydantic in Redis
    @staticmethod
    async def save_list_to_cache(
        r: redis.Redis,
        key: str,
        items: list[BaseModel],
        ttl: int | None = 300,
    ) -> None:

        await r.setex(key, ttl, json.dumps([item.model_dump_json() for item in items]))

    # Aggiorna singolo item in cache
    @staticmethod
    async def upsert_in_cache(
        r: redis.Redis,
        item_id: int | str,
        item: BaseModel,
        key: str = "articoli",
        ttl: int | None = 300,
    ) -> None:

        if await r.exists(key):
            await r.hset(key, str(item_id), item.model_dump_json())
            if ttl is not None:
                await r.expire(key, ttl)

    # Clear all cache
    @staticmethod
    async def clear_cache(r: redis.Redis, key: str = "articoli") -> int:
        return await r.delete(key)

    # Rimuovi più items in cache
    @staticmethod
    async def remove_items_from_cache(
        r: redis.Redis, items_id: list[int | str] | None, key: str = "articoli"
    ) -> int:
        if not items_id:
            return None

        await r.hdel(key, *[str(item) for item in items_id])

    # Rimuovi singolo articolo from cache
    @staticmethod
    async def remove_from_cache(
        r: redis.Redis, item_id: int | str, key: str = "articoli"
    ) -> int:
        return await r.hdel(key, str(item_id))


class ImageRepository:
    # Salva immagine nel server
    @staticmethod
    async def salva_immagine(file: UploadFile, sottocartella: str = "") -> str:

        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Nessun file selezionato",
            )

        estensione = Path(file.filename).suffix.lower()
        if estensione not in settings.allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Formato non valido. Formati ammessi: {', '.join(sorted(settings.allowed_extensions))}",
            )

        contenuto = await file.read()
        if len(contenuto) > settings.max_file_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="L'immagine supera il limite di 5 MB",
            )

        cartella_destinazione = settings.base_upload_dir / sottocartella
        cartella_destinazione.mkdir(parents=True, exist_ok=True)

        nome_file = f"{uuid.uuid4()}{estensione}"
        percorso_completo = cartella_destinazione / nome_file
        percorso_completo.write_bytes(contenuto)

        return f"/{percorso_completo.as_posix()}"

    # Elimina immagine dal server
    @staticmethod
    async def elimina_immagine(img_url: str | None) -> None:

        if not img_url:
            return None

        percorso = Path(img_url.lstrip("/"))
        percorso.unlink(missing_ok=True)
