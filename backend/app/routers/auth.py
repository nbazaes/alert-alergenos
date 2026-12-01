from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import LoginRequest, RegisterRequest, TokenResponse
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Autenticación Seudonimizada"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    alias_clean = payload.alias.strip().lower()
    existing = db.query(User).filter(User.alias == alias_clean).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ese alias ya está en uso. Elige otro seudónimo.",
        )

    user = User(
        alias=alias_clean,
        password_hash=hash_password(payload.password),
        strict_traces=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.alias)
    return TokenResponse(access_token=token, alias=user.alias, user_id=user.id)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    alias_clean = payload.alias.strip().lower()
    user = db.query(User).filter(User.alias == alias_clean).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Alias o contraseña incorrectos.",
        )

    token = create_access_token(user.id, user.alias)
    return TokenResponse(access_token=token, alias=user.alias, user_id=user.id)
