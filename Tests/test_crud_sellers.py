import pytest
import io
from fastapi import HTTPException
from App.models import ArticoloCreate, UserCreate
from App.crud import ArticoloRepository, UserRepository
from Tests.conftest import Payloads


@pytest.mark.anyio
async def test_create_user_seller(db_session):

    new_seller = UserCreate(
        first_name="Mario",
        last_name="Rossi",
        email="seller@gmail.com",
        password="12345678",
    )

    seller = await UserRepository.create_seller(db=db_session, new_user=new_seller)

    assert seller is not None
    assert seller.role == "Seller"


@pytest.mark.anyio
async def test_create_article_seller(db_session, seller):

    articolo_payload = await Payloads.articolo_payload()

    articolo_model = ArticoloCreate.model_validate(articolo_payload)

    nuovo_articolo = await ArticoloRepository.create_articolo(
        current_user=seller, db=db_session, articolo=articolo_model, img_url=None
    )

    assert nuovo_articolo is not None
    assert nuovo_articolo.img_url is None


@pytest.mark.anyio
async def test_create_user_seller_existing(db_session, seller):

    new_seller = UserCreate(
        first_name="Mario", last_name="Rossi", email=seller.email, password="12345678"
    )

    with pytest.raises(HTTPException) as exc_info:
        await UserRepository.create_seller(
            db=db_session,
            new_user=new_seller,
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == f"{seller.email} già esistente"


@pytest.mark.anyio
async def test_sell_article_existing(db_session, articolo, seller):

    new_articolo = ArticoloCreate(
        name=articolo.name,
        desc="testttt",
        prezzo=10.0,
        quantità=1,
        category="casa",
    )

    with pytest.raises(HTTPException) as exc_info:
        await ArticoloRepository.create_articolo(
            current_user=seller,
            db=db_session,
            articolo=new_articolo,
            img_url="test_img/test.jpg",
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == f"{articolo.name} già esistente!"


@pytest.mark.anyio
async def test_sell_article_quantita_non_valida(db_session, seller):

    articolo_create = ArticoloCreate(
        name="testtt", desc="testtt", prezzo=10, quantità=0, category="casa"
    )

    with pytest.raises(HTTPException) as exc_info:
        await ArticoloRepository.create_articolo(
            current_user=seller,
            db=db_session,
            articolo=articolo_create,
            img_url="test_img/test.jpg",
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == f"Quantità : {articolo_create.quantità} non valida"


@pytest.mark.anyio
async def test_sell_article_prezzo_non_valido(db_session, seller):

    articolo_create = ArticoloCreate(
        name="testttt", desc="testttt", prezzo=0, quantità=10, category="casa"
    )

    with pytest.raises(HTTPException) as exc_info:
        await ArticoloRepository.create_articolo(
            current_user=seller,
            db=db_session,
            articolo=articolo_create,
            img_url="test_img/test.jpg",
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == f"Prezzo: {articolo_create.prezzo} non valido"


@pytest.mark.anyio
async def test_lista_articoli_in_vendita(db_session, seller, articolo_factory):

    articolo1 = await articolo_factory()
    articolo2 = await articolo_factory()

    articoli = await ArticoloRepository.get_articles_selled(
        current_user=seller, db=db_session
    )

    assert articoli is not None
    assert len(articoli) == 2
