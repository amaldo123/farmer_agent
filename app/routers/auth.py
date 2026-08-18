from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.farmer import Farmer
from app.models.location import Location
from app.models.token import RefreshToken
from app.schemas.auth import (
    FarmerRegister, FarmerLogin, TokenResponse, RefreshTokenRequest, AccessTokenResponse
)
from app.core.security import (
    hash_password, verify_password, create_access_token, create_refresh_token, hash_token
)
from app.config import settings

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: FarmerRegister, db: Session = Depends(get_db)):
    # 1. Check if phone number is already registered
    try:
        existing = db.query(Farmer).filter(Farmer.phone_number == payload.phone_number).first()
    except Exception as e:
        db.rollback()
        from app.database import engine, Base
        import app.models
        Base.metadata.create_all(bind=engine)
        existing = db.query(Farmer).filter(Farmer.phone_number == payload.phone_number).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number is already registered"
        )
    
    # 2. Hash password & create Farmer + Location in a single transaction
    hashed_pwd = hash_password(payload.password)
    farmer = Farmer(
        phone_number=payload.phone_number,
        hashed_password=hashed_pwd,
        name=payload.name,
        preferred_language=payload.preferred_language
    )
    db.add(farmer)
    db.flush()  # populate farmer.id

    location = Location(
        farmer_id=farmer.id,
        region=payload.region,
        city_or_woreda=payload.city_or_woreda,
        latitude=payload.latitude,
        longitude=payload.longitude
    )
    db.add(location)
    db.commit()
    db.refresh(farmer)

    # 3. Create tokens
    access_token = create_access_token(subject=farmer.id)
    raw_refresh = create_refresh_token()
    token_hash = hash_token(raw_refresh)

    ref_token_obj = RefreshToken(
        farmer_id=farmer.id,
        token_hash=token_hash,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        revoked=False
    )
    db.add(ref_token_obj)
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: FarmerLogin, db: Session = Depends(get_db)):
    try:
        farmer = db.query(Farmer).filter(Farmer.phone_number == payload.phone_number).first()
    except Exception as e:
        db.rollback()
        from app.database import engine, Base
        import app.models
        Base.metadata.create_all(bind=engine)
        farmer = db.query(Farmer).filter(Farmer.phone_number == payload.phone_number).first()
    if not farmer or not verify_password(payload.password, farmer.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid phone number or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 2. Issue access token
    access_token = create_access_token(subject=farmer.id)

    # 3. Issue refresh token
    raw_refresh_token = create_refresh_token()
    token_hash = hash_token(raw_refresh_token)
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    refresh_db_token = RefreshToken(
        farmer_id=farmer.id,
        token_hash=token_hash,
        expires_at=expires_at,
        revoked=False
    )
    db.add(refresh_db_token)
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh_token
    )


@router.post("/refresh", response_model=AccessTokenResponse)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    t_hash = hash_token(payload.refresh_token)
    db_token = db.query(RefreshToken).filter(RefreshToken.token_hash == t_hash).first()

    if not db_token or db_token.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked refresh token"
        )

    now = datetime.now(timezone.utc)
    token_exp = db_token.expires_at
    if token_exp.tzinfo is None:
        token_exp = token_exp.replace(tzinfo=timezone.utc)

    if token_exp < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Expired refresh token"
        )

    new_access_token = create_access_token(subject=db_token.farmer_id)
    return AccessTokenResponse(access_token=new_access_token)


@router.post("/logout")
def logout(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    t_hash = hash_token(payload.refresh_token)
    db_token = db.query(RefreshToken).filter(RefreshToken.token_hash == t_hash).first()
    if db_token:
        db_token.revoked = True
        db.commit()

    return {"message": "Successfully logged out"}
