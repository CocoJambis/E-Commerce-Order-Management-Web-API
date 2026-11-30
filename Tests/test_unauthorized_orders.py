import pytest


@pytest.mark.anyio
async def test_add_order(client):

    payload = {"articoli": [{"articolo_id": 1, "quantità": 20}]}

    response = await client.post("/ordini/create", json=payload)

    assert response.status_code == 401


@pytest.mark.anyio
async def test_delete_order(client):

    response = await client.delete("/ordini/delete/1")

    assert response.status_code == 401


@pytest.mark.anyio
async def test_crea_ordine_single_item(client):

    response = await client.post("/ordini/1")

    assert response.status_code == 401


@pytest.mark.anyio
async def test_dettagli_ordine(client):

    response = await client.get("/ordini/details/1")

    assert response.status_code == 401


@pytest.mark.anyio
async def test_get_my_orders(client):

    response = await client.get("/ordini/my_orders")

    assert response.status_code == 401
