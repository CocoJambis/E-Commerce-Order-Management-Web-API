import pytest
import io
import os
from Tests.conftest import Payloads


@pytest.mark.anyio
async def test_create_articolo_admin(client, admin_token):

    headers = {"Authorization": f"Bearer {admin_token}"}

    json = await Payloads.articolo_payload()

    response = await client.post("/admin/articolo", headers=headers, data=json)

    assert response.status_code == 200, response.json()


@pytest.mark.anyio
async def test_create_articolo_admin_with_image(client, admin_token):

    headers = {"Authorization": f"Bearer {admin_token}"}
    form_data = await Payloads.articolo_payload()

    fake_image = io.BytesIO(b"contenuto_fake")
    files = {"immagine": ("testo_foto.jpg", fake_image, "image/jpeg")}

    img_path = None

    try:
        response = await client.post(
            "/admin/articolo", headers=headers, data=form_data, files=files
        )

        assert response.status_code == 200
        data = response.json()
        assert response.json()["img_url"] is not None

        img_path = data["img_url"].lstrip("/")

    finally:
        if img_path and os.path.exists(img_path):
            os.remove(img_path)


@pytest.mark.anyio
async def test_modifica_articolo(client, admin_token, articolo):

    headers = {"Authorization": f"Bearer {admin_token}"}

    payload = {"prezzo": 20}

    response = await client.put(f"admin/{articolo.id}", headers=headers, json=payload)

    assert response.status_code == 200
    assert articolo.prezzo == 20


@pytest.mark.anyio
async def test_aggiungi_giacenza_articolo(client, admin_token, articolo):

    headers = {"Authorization": f"Bearer {admin_token}"}

    payload = {"quantità": 20}

    response = await client.put(
        f"/admin/aggiungigiacenza/{articolo.id}", headers=headers, json=payload
    )

    assert response.status_code == 200
    assert articolo.quantità == 40


@pytest.mark.anyio
async def test_delete_articolo(client, admin_token, articolo):

    assert articolo.id == 1

    headers = {"Authorization": f"Bearer {admin_token}"}

    response = await client.delete(f"/admin/articolo/{articolo.id}", headers=headers)

    assert response.status_code == 200


@pytest.mark.anyio
async def test_users_list(client, admin_token):

    headers = {"Authorization": f"Bearer {admin_token}"}

    response = await client.get("/admin/users", headers=headers)

    assert response.status_code == 200


@pytest.mark.anyio
async def test_delete_user(client, admin_token):

    headers = {"Authorization": f"Bearer {admin_token}"}

    response = await client.delete("/admin/user/1", headers=headers)

    assert response.status_code == 200


@pytest.mark.anyio
async def test_get_all_orders(client, admin_token):

    headers = {"Authorization": f"Bearer {admin_token}"}

    response = await client.get("/admin/orders", headers=headers)

    assert response.status_code == 200


@pytest.mark.anyio
async def test_get_articoli_ordinati(client, admin_token, order):

    headers = {"Authorization": f"Bearer {admin_token}"}

    response = await client.get(f"/admin/articoliordinati/{order.id}", headers=headers)

    assert response.status_code == 200


@pytest.mark.anyio
async def test_delete_order(client, admin_token, order):

    headers = {"Authorization": f"Bearer {admin_token}"}

    response = await client.delete(f"/admin/orders/{order.id}", headers=headers)

    assert response.status_code == 200
