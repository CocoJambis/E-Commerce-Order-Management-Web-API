import pytest


@pytest.mark.anyio
async def test_create_order(client, user_token, cart_with_item):

    headers = {"Authorization": f"Bearer {user_token}"}

    payload = {"indirizzo" : "indirizzo test, 1"}

    response = await client.post("/ordini/create", headers=headers, params=payload)

    assert response.status_code == 200, response.json()


@pytest.mark.anyio
async def test_create_order_carrello_vuoto(client, user_token, cart):

    headers = {"Authorization": f"Bearer {user_token}"}
    payload = {"indirizzo" : "indirizzo test, 1"}
    response = await client.post("/ordini/create", headers=headers, params= payload)

    assert response.status_code == 404


@pytest.mark.anyio
async def test_rimuovi_ordine(client, user_token, order):

    headers = {"Authorization": f"Bearer {user_token}"}

    response = await client.delete(f"/ordini/delete/{order.id}", headers=headers)

    assert response.status_code == 200
