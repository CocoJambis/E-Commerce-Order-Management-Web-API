from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from App.db import get_session

from App.models import UserResponse, UserCreate, Token

from App.crud import (
    UserRepository,
    login_for_access_token,
)
from App.auth import OAuth2PasswordRequestForm


router = APIRouter(prefix="/users", tags=["Users"])


# Registra Utente
@router.post("/register", response_model=UserResponse)
async def create_user(new_user: UserCreate, db: AsyncSession = Depends(get_session)):
    return await UserRepository.create_user(db=db, new_user=new_user)


# Token
@router.post("/token", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_session),
):
    return await login_for_access_token(form_data=form_data, db=db)
