from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from App.db import get_session, get_redis
from App.models import UserResponse, UserCreate, Token, RefreshTokenRequest, TokenPair

from App.crud import (
    UserRepository,
    RedisRepository,
    login_for_access_token,
)
from App.auth import OAuth2PasswordRequestForm, refresh_token
import redis.asyncio as redis


router = APIRouter(prefix="/users", tags=["Users"])


# Registra Utente
@router.post("/register", response_model=UserResponse)
async def create_user(
    new_user: UserCreate,
    db: AsyncSession = Depends(get_session),
    r: redis.Redis = Depends(get_redis),
):

    user = await UserRepository.create_user(db=db, new_user=new_user)

    user_schema = UserResponse.model_validate(user)
    await RedisRepository.upsert_in_cache(r, user.id, user_schema, "users")

    return user


# Token
@router.post("/token", response_model=TokenPair)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_session),
):
    return await login_for_access_token(form_data=form_data, db=db)


# Refresh Token
@router.post("/token/refresh", response_model=Token)
async def create_refresh_token(body: RefreshTokenRequest):

    return await refresh_token(body.refresh_token)
