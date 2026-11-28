import pytest
from sqlalchemy import select
from App.models import User


@pytest.mark.anyio
async def test_lista_user_orders(client, user_token):

    token = user_token

    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("ordini/my_orders", headers=headers)

    assert response.status_code == 200


@pytest.mark.anyio
async def test_dettagli_ordine(client, user_token, order):

    headers = {"Authorization": f"Bearer {user_token}"}

    response = await client.get("/ordini/details/1", headers=headers)

    assert response.status_code == 200, f"Errore : {response.text}"
