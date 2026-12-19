import pytest
from httpx import AsyncClient
from Tests.conftest import Payloads


@pytest.mark.anyio
async def test_register_seller(client):

    payload = await Payloads.seller_payload()

    response = await client.post("/seller/register/seller", json=payload)

    assert response.status_code == 200


@pytest.mark.anyio
async def test_sell_article(client, seller_token):

    headers = {"Authorization": f"Bearer {seller_token}"}

    articolo_payload = await Payloads.articolo_payload()

    response_sell = await client.post(
        "/seller/sell", headers=headers, data=articolo_payload
    )

    assert response_sell.status_code == 200


@pytest.mark.anyio
async def test_get_articles(client, seller_token):

    headers = {"Authorization": f"Bearer {seller_token}"}

    response = await client.get("/seller/articles", headers=headers)

    assert response.status_code == 200


@pytest.mark.anyio
async def test_change_price_article(client, seller_token, articolo):

    headers = {"Authorization": f"Bearer {seller_token}"}

    payload = {
        "prezzo": 20.0,
    }

    response = await client.put(
        f"/seller/articles/price/{articolo.id}", json=payload, headers=headers
    )

    assert response.status_code == 200
    assert response.json()["prezzo"] == 20.0
    assert response.json()["seller_id"] == 1


@pytest.mark.anyio
async def test_delete_selled_article(client, seller_token, articolo):

    headers = {"Authorization": f"Bearer {seller_token}"}

    response = await client.delete(f"/seller/articles/{articolo.id}", headers=headers)

    assert response.status_code == 200
