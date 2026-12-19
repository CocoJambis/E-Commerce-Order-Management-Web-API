import pytest


@pytest.mark.anyio
async def test_register_user_success(client):

    payload = {
        "first_name": "mario",
        "last_name": "rossi",
        "email": "mario.rossi@gmail.com",
        "password": "12345678",
    }

    response = await client.post("/users/register", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["email"] == "mario.rossi@gmail.com"
    assert data["first_name"] == "mario"
    assert data["last_name"] == "rossi"
    assert "password" not in data


@pytest.mark.anyio
async def test_login_success(client):

    payload = {
        "first_name": "mario",
        "last_name": "rossi",
        "email": "mario.rossi@gmail.com",
        "password": "12345678",
    }

    await client.post("/users/register", json=payload)

    login_payload = {"username": "mario.rossi@gmail.com", "password": "12345678"}

    response = await client.post("/users/token", data=login_payload)

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.anyio
async def test_login_wrong_password(client):

    payload = {
        "first_name": "mario",
        "last_name": "rossi",
        "email": "mario.rossi@gmail.com",
        "password": "12345678",
    }

    await client.post("/users/register", json=payload)

    login_payload = {"username": "mario.rossi@gmail.com", "password": "2123"}

    response = await client.post("/users/token", data=login_payload)

    assert response.status_code == 401
    assert response.json()["detail"] == "Username o password errati!"


@pytest.mark.anyio
async def test_token_access(client):

    register_payload = {
        "first_name": "mario",
        "last_name": "rossi",
        "email": "mario.rossi@gmail.com",
        "password": "12345678",
    }

    await client.post("/users/register", json=register_payload)

    login_payload = {"username": "mario.rossi@gmail.com", "password": "12345678"}

    response = await client.post("/users/token", data=login_payload)
    token = response.json()["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    response_token = await client.get("/ordini/my_orders", headers=headers)

    assert response_token.status_code == 200


@pytest.mark.anyio
async def test_generate_refresh_token(client):

    register_payload = {
        "first_name": "mario",
        "last_name" : "rossi",
        "email" : "mario.rossi@gmail.com",
        "password" : "12345678",
    }    

    await client.post("/users/register", json=register_payload)

    login_payload = {"username" : "mario.rossi@gmail.com", "password": "12345678"}

    response = await client.post("/users/token", data=login_payload)
    access_token = response.json()["access_token"]
    refresh_token = response.json()["refresh_token"]

    assert response.status_code == 200
    assert refresh_token is not None
    assert access_token is not None
    
        
@pytest.mark.anyio
async def test_generate_new_access_token(client):

    register_payload = {
            "first_name": "mario",
            "last_name" : "rossi",
            "email" : "mario.rossi@gmail.com",
            "password" : "12345678",
    }    

    await client.post("/users/register", json=register_payload)

    login_payload = {"username" : "mario.rossi@gmail.com", "password": "12345678"}

    response_token = await client.post("/users/token", data=login_payload)
    assert response_token.status_code == 200

    access_token = response_token.json()["access_token"]
    refresh_token = response_token.json()["refresh_token"]

    refresh_data = {"refresh_token": refresh_token}

    response = await client.post("/users/token/refresh", json=refresh_data)

    assert response.status_code == 200
    assert response.json()["access_token"] != access_token

@pytest.mark.anyio
async def test_generate_new_access_token_with_wrong_refresh_token(client):

    register_payload = {
                "first_name": "mario",
                "last_name" : "rossi",
                "email" : "mario.rossi@gmail.com",
                "password" : "12345678",
        }    
    
    await client.post("/users/register", json=register_payload)

    login_payload = {"username" : "mario.rossi@gmail.com", "password": "12345678"}

    response_token = await client.post("/users/token", data=login_payload)
    assert response_token.status_code == 200

    refresh_data = {"refresh_token": "21ub3ibjerw89vc09j0so231hvegd09vn3ev98"}

    response = await client.post("/users/token/refresh", json=refresh_data)

    assert response.status_code == 401





    