import pytest
from fastapi import HTTPException
from App.crud import OrderRepository


@pytest.mark.anyio
async def test_create_order(db_session, user, cart_with_item, articolo):
    order = await OrderRepository.create_order(
        db=db_session, current_user=user, indirizzo="indirizzo test, 4"
    )

    assert order is not None
    assert order[0].user_id == user.id
    assert order[0].total == articolo.prezzo


@pytest.mark.anyio
async def test_create_order_empty_cart(db_session, user):

    with pytest.raises(HTTPException) as exc_info:
        await OrderRepository.create_order(
            db=db_session, current_user=user, indirizzo="indirizzo test, 4"
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Il tuo carrello è vuoto"


@pytest.mark.anyio
async def test_create_order_quantita_non_disponibile(
    db_session, user, cart_item_factory, articolo
):

    order_articolo = await cart_item_factory(quantity=200)

    with pytest.raises(HTTPException) as exc_info:
        await OrderRepository.create_order(
            db=db_session, current_user=user, indirizzo="indirizzo test, 4"
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == f"Quantità insufficente per {articolo.name}"


@pytest.mark.anyio
async def test_all_orders(db_session, order):

    orders = await OrderRepository.all_orders(db_session)

    assert len(orders) == 1


@pytest.mark.anyio
async def test_delete_order_admin(db_session, order):

    response, articoli_id = await OrderRepository.delete_order_admin(
        order_id=order.id, db=db_session
    )

    assert response == f"Ordine con id {order.id} eliminato!"


@pytest.mark.anyio
async def test_delete_order_admin_not_found(db_session):

    with pytest.raises(HTTPException) as exc_info:
        await OrderRepository.delete_order_admin(
            order_id=1,
            db=db_session,
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == f"Ordine con id : 1 non trovato"


@pytest.mark.anyio
async def test_create_order_single_article(db_session, user, articolo):

    order, order_item_data = await OrderRepository.create_order_article(
        db=db_session,
        current_user=user,
        articolo_id=articolo.id,
        quantita=1,
        indirizzo="indirizzo test, 4",
    )

    assert order is not None
    assert order.user_id == user.id


@pytest.mark.anyio
async def test_create_order_single_article_not_found(db_session, user):

    with pytest.raises(HTTPException) as exc_info:
        await OrderRepository.create_order_article(
            db=db_session,
            current_user=user,
            articolo_id=1,
            indirizzo="indirizzo test, 4",
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Articolo non esistente"


@pytest.mark.anyio
async def test_create_order_single_article_giacenza_non_disponibile(
    db_session, user, articolo
):

    with pytest.raises(HTTPException) as exc_info:
        await OrderRepository.create_order_article(
            db=db_session,
            current_user=user,
            articolo_id=articolo.id,
            quantita=200,
            indirizzo="indirizzo test, 4",
        )

    assert exc_info.value.status_code == 400
    assert (
        exc_info.value.detail
        == f"Giacenza disponibile per {articolo.name}: {articolo.quantità}"
    )


@pytest.mark.anyio
async def test_view_my_orders(db_session, user, order):

    orders = await OrderRepository.view_my_orders(
        current_user=user,
        db=db_session,
    )

    assert len(orders) == 1


@pytest.mark.anyio
async def test_delete_order_user(db_session, user, order):

    order_deleted_response, articoli_id = await OrderRepository.delete_order_user(
        current_user=user,
        order_id=order.id,
        db=db_session,
    )

    assert order_deleted_response == f"Ordine con id {order.id} eliminato con successo"


@pytest.mark.anyio
async def test_delete_order_user_not_yours(db_session, user_factory, order):

    user2 = await user_factory()

    with pytest.raises(HTTPException) as exc_info:
        await OrderRepository.delete_order_user(
            current_user=user2,
            order_id=order.id,
            db=db_session,
        )

    assert exc_info.value.status_code == 404
    assert (
        exc_info.value.detail
        == "ID non presente nei tuoi ordini o non hai nessun ordine attivo."
    )


@pytest.mark.anyio
async def test_delete_order_user_order_not_found(db_session, user):

    with pytest.raises(HTTPException) as exc_info:
        await OrderRepository.delete_order_user(
            current_user=user,
            order_id=1,
            db=db_session,
        )

    assert exc_info.value.status_code == 404
    assert (
        exc_info.value.detail
        == "ID non presente nei tuoi ordini o non hai nessun ordine attivo."
    )


@pytest.mark.anyio
async def test_dettagli_ordine(db_session, user, order_articolo):

    dettagli = await OrderRepository.dettagli_ordine(
        current_user=user, order_id=order_articolo.order_id, db=db_session
    )

    assert dettagli is not None
    assert len(dettagli) == 1
