from pwdlib import PasswordHash
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import jwt
from datetime import datetime, timedelta, UTC
from App.config import settings
from typing import Optional
from App.models import TokenData
from fastapi import HTTPException, status

pwd_context = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="users/token")


# Verifica password
def verify_pwd(plain_pwd: str, hashed_pwd: str) -> bool:
    return pwd_context.verify(plain_pwd, hashed_pwd)


# Hash password
def get_pwd_hash(password: str) -> str:
    return pwd_context.hash(password)


# Crea Token
def create_access_token(
    data: dict,
    token_type: str = "access",
    expires_delta: Optional[timedelta] = None,
) -> str:

    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + (
            timedelta(days=7) if token_type == "refresh" else timedelta(minutes=15)
        )

    key = (
        settings.secret_key_refresh if token_type == "refresh" else settings.secret_key
    )

    to_encode.update({"exp": expire, "type": token_type})

    return jwt.encode(to_encode, key, algorithm=settings.algorithm)


# Refresh Token
def refresh_token(refresh_token: str) -> dict[str, str]:
    try:
        payload = jwt.decode(
            refresh_token, settings.secret_key_refresh, algorithms=[settings.algorithm]
        )

        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token non valido per il refresh",
            )

        user_email = payload.get("sub")
        if user_email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Payload non valido"
            )

        new_access_token = create_access_token(
            {"sub": user_email},
            expires_delta=timedelta(minutes=15),
            key=settings.secret_key,
        )
        return {"access_token": new_access_token, "token_type": "bearer"}

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token scaduto, rifare il login",
        )

    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token non valido"
        )


# Verifica Token
def verify_token(token: str) -> TokenData:
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenziali errate!"
            )
        return TokenData(email=email)

    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token Scaduto"
        )
