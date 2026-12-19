import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from main import app
from App.db import get_session
from App.models import Base, User, Articolo, Order, Cart, CartItem, OrderArticolo
from App.auth import create_access_token


DB_TEST = "sqlite+aiosqlite:///:memory:"


# Fabbrica User -> User
@pytest.fixture
def user_factory(db_session: AsyncSession):
    counter = 0

    async def _create_user(**kwargs) -> User:
        nonlocal counter
        counter += 1

        defaults = {
            "first_name": "Mario",
            "last_name": "Rossi",
            "email": f"user{counter}@gmail.com",
            "hashed_pwd": "12345678",
            "role": "User",
        }

        defaults.update(kwargs)
        user = User(**defaults)
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        return user

    return _create_user


# Return -> User
@pytest.fixture
async def user(user_factory) -> User:
    return await user_factory()


# Return -> Seller
@pytest.fixture
async def seller(user_factory) -> User:
    return await user_factory(email="seller@gmail.com", role="Seller")


# Fabbrica Articolo -> Articolo
@pytest.fixture
def articolo_factory(db_session: AsyncSession, seller: User):
    counter = 0

    async def _create_articolo(**kwargs) -> Articolo:
        nonlocal counter
        counter += 1

        defaults = {
            "name": f"Articolo {counter}",
            "desc": "Descrizione test",
            "prezzo": 10.0,
            "quantità": 20,
            "seller_id": seller.id,
            "seller_name": seller.first_name,
            "category": "casa",
        }

        defaults.update(kwargs)
        articolo = Articolo(**defaults)
        db_session.add(articolo)
        await db_session.commit()
        await db_session.refresh(articolo)
        return articolo

    return _create_articolo


# Return -> Articolo
@pytest.fixture
async def articolo(articolo_factory) -> Articolo:
    return await articolo_factory()


# Aggiunge un'ordine al database
@pytest.fixture
async def order(db_session: AsyncSession, articolo: Articolo, user: User):

    order = Order(
        user_id=user.id,
        total=float(articolo.prezzo),
        indirizzo_spedizione="test indirizzo, 4",
    )

    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    return order


# Fabbrica OrderArticolo -> OrderArticolo
@pytest.fixture
def order_articolo_factory(db_session: AsyncSession, order: Order, articolo: Articolo):
    async def _create_order_articolo(
        order: Order = order, product: Articolo = articolo, quantità: int = 1
    ) -> OrderArticolo:

        item = OrderArticolo(
            order_id=order.id,
            articolo_id=product.id,
            articolo_name=product.name,
            quantità_ordinata=quantità,
        )

        db_session.add(item)
        await db_session.commit()
        await db_session.refresh(item)
        return item

    return _create_order_articolo


# OrderArticolo -> OrderArticolo
@pytest.fixture
async def order_articolo(order_articolo_factory) -> OrderArticolo:
    return await order_articolo_factory()


# Crea carrello
@pytest.fixture
async def cart(db_session: AsyncSession, user: User) -> Cart:
    new_cart = Cart(
        user_id=user.id,
        user_email=user.email,
    )
    db_session.add(new_cart)
    await db_session.commit()
    await db_session.refresh(new_cart)
    return new_cart


# Aggiunge articolo al carrello
@pytest.fixture
def cart_item_factory(db_session: AsyncSession, cart: Cart, articolo: Articolo):
    async def _add_item(product: Articolo = articolo, quantity: int = 1) -> CartItem:
        item = CartItem(
            cart_id=cart.id,
            product_id=product.id,
            quantity=quantity,
            prezzo=product.prezzo,
            name=product.name,
            seller_name=product.seller_name,
        )

        db_session.add(item)
        await db_session.commit()
        await db_session.refresh(item)
        return item

    return _add_item


# Carrello con articolo -> CartItem
@pytest.fixture
async def cart_with_item(cart_item_factory) -> CartItem:
    return await cart_item_factory()


# Crea token
@pytest.fixture
def token_factory():
    async def _create_token(user: User) -> str:
        return await create_access_token(data={"sub": user.email})

    return _create_token


# User Token
@pytest.fixture
async def user_token(user: User, token_factory) -> str:
    return await token_factory(user)


# Seller Token
@pytest.fixture
async def seller_token(seller, token_factory):
    return await token_factory(seller)


# Admin Token
@pytest.fixture
async def admin_token(user_factory, token_factory) -> str:
    admin = await user_factory(role="Admin")
    return await token_factory(admin)


# Payloads
class Payloads:
    @staticmethod
    async def articolo_payload() -> dict:

        return {
            "name": "testtt",
            "desc": "testtt",
            "prezzo": 20,
            "quantità": 20,
            "category": "casa",
        }

    @staticmethod
    async def admin_payload() -> dict:

        return {
            "first_name": "mario",
            "last_name": "rossi",
            "email": "mario.rossi@gmail.com",
            "password": "12345678",
        }

    @staticmethod
    async def order_payload() -> dict:

        return {"articoli": [{"articolo_id": 1, "quantità": 20}]}

    @staticmethod
    async def seller_payload() -> dict:

        return {
            "first_name": "mario",
            "last_name": "rossi",
            "email": "mario.rossi@gmail.com",
            "password": "12345678",
            "role": "Seller",
        }


# Anyio per async
@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


# Engine
@pytest.fixture(scope="session")
async def db_engine():

    engine = create_async_engine(DB_TEST, connect_args={"check_same_thread": False})
    yield engine


# Session
@pytest.fixture(scope="function")
async def db_session(db_engine):

    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = async_sessionmaker(
        bind=db_engine, expire_on_commit=False, class_=AsyncSession
    )

    async with async_session() as session:
        yield session

    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# Client
@pytest.fixture
async def client(db_session):

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_session] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
