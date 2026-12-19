import pytest


@pytest.mark.anyio
async def test_sell(client, user_token):

    token = user_token

    headers = {"Authorization": f"Bearer {token}"}

    payload = {"name": "test", "desc": "test", "prezzo": 20, "quantità": 20}

    response = await client.post("/seller/sell", headers=headers, json=payload)

    assert response.status_code == 401


@pytest.mark.anyio
async def test_list_sell(client, user_token):

    token = user_token

    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/seller/articles", headers=headers)

    assert response.status_code == 401


@pytest.mark.anyio
async def test_seller_change_price(client, articolo):

    payload = {"prezzo": 20.0}

    response = await client.put(f"/seller/articles/price/{articolo.id}", json=payload)

    assert response.status_code == 401


@pytest.mark.anyio
async def test_seller_change_price_wrong_token(client, articolo, user_token):

    headers = {"Authorization": f"Bearer {user_token}"}

    response = await client.put(
        f"/seller/articles/price/{articolo.id}", headers=headers
    )

    assert response.status_code == 401


@pytest.mark.anyio
async def test_delete_seller_article_not_yours(
    client, user_factory, token_factory, articolo
):

    seller_2 = await user_factory(role="Seller")
    token_seller_2 = await token_factory(seller_2)

    headers = {"Authorization": f"Bearer {token_seller_2}"}

    response = await client.delete(f"/seller/articles/{articolo.id}", headers=headers)
    assert response.status_code == 404
