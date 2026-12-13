import pytest
from App.crud import ArticoloRepository
from App.models import ModificaPrezzoArticolo, ModificaGiacenzaArticolo, ArticoloCreate
from fastapi import HTTPException


@pytest.mark.anyio
async def test_create_articolo_with_image(db_session, seller):

    payload = ArticoloCreate(
        name="Tabolo", desc="Test123", prezzo=10.0, quantità=1, category="casa"
    )

    nuovo_articolo = await ArticoloRepository.create_articolo(
        current_user=seller,
        db=db_session,
        articolo=payload,
        img_url="/test_images/test.jpg",
    )

    assert nuovo_articolo.id is not None
    assert nuovo_articolo.name == payload.name
    assert nuovo_articolo.desc == payload.desc
    assert nuovo_articolo.prezzo == payload.prezzo
    assert nuovo_articolo.quantità == payload.quantità
    assert nuovo_articolo.seller_id == seller.id
    assert nuovo_articolo.img_url == "/test_images/test.jpg"


@pytest.mark.anyio
async def test_create_article_without_image(db_session, seller):

    payload = ArticoloCreate(
        name="Test_no_image",
        desc="aaaaaaaaa",
        prezzo=20.0,
        quantità=20,
        category="casa",
    )

    nuovo_articolo = await ArticoloRepository.create_articolo(
        current_user=seller,
        db=db_session,
        articolo=payload,
    )

    assert nuovo_articolo.id is not None
    assert nuovo_articolo.img_url is None


@pytest.mark.anyio
async def test_create_articolo_existing(db_session, seller, articolo):

    payload = ArticoloCreate(
        name=articolo.name,
        desc="Testttt",
        prezzo=10.0,
        quantità=1,
        category="casa",
    )

    with pytest.raises(HTTPException) as exc_info:
        await ArticoloRepository.create_articolo(
            current_user=seller,
            db=db_session,
            articolo=payload,
            img_url="test_img/test.jpg",
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == f"{articolo.name} già esistente!"


@pytest.mark.anyio
async def test_list_all_articoli(db_session, articolo_factory):

    articolo1 = await articolo_factory()
    articolo2 = await articolo_factory()
    articolo3 = await articolo_factory()

    list_articoli = await ArticoloRepository.all_articoli(db=db_session)

    assert list_articoli is not None
    assert len(list_articoli) == 3
    assert list_articoli[0].name == f"{articolo1.name}"
    assert list_articoli[1].name == f"{articolo2.name}"
    assert list_articoli[2].name == f"{articolo3.name}"


@pytest.mark.anyio
async def test_lista_articoli_ordinati_by_order_id(db_session, order, order_articolo):

    articoli = await ArticoloRepository.lista_articoli_ordinati_by_order_id(
        order_id=order.id, db=db_session
    )

    assert articoli is not None
    assert len(articoli) == 1


@pytest.mark.anyio
async def test_lista_articoli_ordinati_by_order_id_not_existing(db_session):

    with pytest.raises(HTTPException) as exc_info:
        await ArticoloRepository.lista_articoli_ordinati_by_order_id(
            order_id=1, db=db_session
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Ordine con id : 1 inesistente!"


@pytest.mark.anyio
async def test_delete_articolo(db_session, articolo):

    articolo_delete = await ArticoloRepository.delete_articolo(
        articolo.id, db=db_session
    )

    assert articolo_delete == "Articolo con id : 1 eliminato dal database!"


@pytest.mark.anyio
async def test_delete_articolo_not_existing(db_session):

    with pytest.raises(HTTPException) as exc_info:
        await ArticoloRepository.delete_articolo(articolo_id=1, db=db_session)

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Articolo con id : 1 non esistente nel database!"


@pytest.mark.anyio
async def test_modifica_prezzo_articolo(db_session, articolo):

    assert articolo.prezzo == articolo.prezzo

    nuovo_prezzo = ModificaPrezzoArticolo(prezzo=20.0)

    await ArticoloRepository.prezzo_articolo(
        nuovo_prezzo=nuovo_prezzo, articolo_id=articolo.id, db=db_session
    )

    assert articolo.prezzo == nuovo_prezzo.prezzo


@pytest.mark.anyio
async def test_modifica_prezzo_articolo_not_existing(db_session):

    nuovo_prezzo = ModificaPrezzoArticolo(prezzo=20)

    with pytest.raises(HTTPException) as exc_info:
        await ArticoloRepository.prezzo_articolo(
            nuovo_prezzo=nuovo_prezzo, articolo_id=1, db=db_session
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Articolo con id : 1 non trovato"


@pytest.mark.anyio
async def test_modifica_giacenza_articolo(db_session, articolo):

    nuova_giacenza = ModificaGiacenzaArticolo(quantità=30)

    assert articolo.quantità == articolo.quantità

    result = await ArticoloRepository.modifica_giacenza(
        articolo_id=articolo.id, nuova_giacenza=nuova_giacenza, db=db_session
    )

    assert result.quantità == 50


@pytest.mark.anyio
async def test_modifica_giacenza_articolo_not_existing(db_session):

    nuova_giacenza = ModificaGiacenzaArticolo(quantità=10)

    with pytest.raises(HTTPException) as exc_info:
        await ArticoloRepository.modifica_giacenza(
            articolo_id=1, nuova_giacenza=nuova_giacenza, db=db_session
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Articolo con id : 1 non trovato"


@pytest.mark.anyio
async def test_search_articles_by_name(db_session, articolo_factory):

    articolo1 = await articolo_factory()
    articolo2 = await articolo_factory()

    articoli = await ArticoloRepository.find_article(db=db_session, nome="Articolo")

    assert len(articoli) == 2


@pytest.mark.anyio
async def test_search_articles_by_category(db_session, articolo_factory):

    articolo1 = await articolo_factory()
    articolo2 = await articolo_factory()

    articoli = await ArticoloRepository.find_article(db=db_session, category="casa")

    assert len(articoli) == 2


@pytest.mark.anyio
async def test_search_articles_by_name_and_category(db_session, articolo_factory):

    articolo1 = await articolo_factory()
    articolo2 = await articolo_factory()

    articoli = await ArticoloRepository.find_article(
        db=db_session, category="casa", nome="Articolo"
    )

    assert len(articoli) == 2
