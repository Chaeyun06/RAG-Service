"""인증 관련 유틸리티 (PostgreSQL 사용)"""
import os
from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db, User as DBUser

# 비밀번호 해싱
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT 설정
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-this-in-production-please-123456789")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7일

# HTTP Bearer 토큰 스키마
security = HTTPBearer()


# ==================== Pydantic Models ====================

class User(BaseModel):
    """사용자 모델 (응답용)"""
    username: str
    email: str
    full_name: Optional[str] = None
    is_active: bool = True

    class Config:
        from_attributes = True  # SQLAlchemy 모델에서 변환 가능


class UserInDB(User):
    """DB에 저장되는 사용자 (해시된 비밀번호 포함)"""
    hashed_password: str


class UserRegister(BaseModel):
    """회원가입 요청"""
    username: str
    email: str
    password: str
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    """로그인 요청"""
    username: str
    password: str


class Token(BaseModel):
    """토큰 응답"""
    access_token: str
    token_type: str
    user: User


# ==================== Password Utils ====================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """비밀번호 검증"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """비밀번호 해싱"""
    return pwd_context.hash(password)


# ==================== User Database Operations ====================

def get_user(db: Session, username: str) -> Optional[DBUser]:
    """사용자 조회"""
    return db.query(DBUser).filter(DBUser.username == username).first()


def get_user_by_email(db: Session, email: str) -> Optional[DBUser]:
    """이메일로 사용자 조회"""
    return db.query(DBUser).filter(DBUser.email == email).first()


def create_user(db: Session, user_data: UserRegister) -> DBUser:
    """사용자 생성"""
    # 중복 체크
    if get_user(db, user_data.username):
        raise HTTPException(status_code=400, detail="Username already exists")
    
    if get_user_by_email(db, user_data.email):
        raise HTTPException(status_code=400, detail="Email already exists")
    
    # 사용자 생성
    hashed_password = get_password_hash(user_data.password)
    db_user = DBUser(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name,
        is_active=True,
        is_verified=False
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user


def authenticate_user(db: Session, username: str, password: str) -> Optional[DBUser]:
    """사용자 인증"""
    user = get_user(db, username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


# ==================== JWT Token ====================

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """JWT 액세스 토큰 생성"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    """JWT 토큰 디코드"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


# ==================== Dependencies ====================

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: Session = Depends(get_db)
) -> User:
    """현재 인증된 사용자 가져오기 (Dependency)"""
    token = credentials.credentials
    
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = decode_token(token)
    if payload is None:
        raise credentials_exception
    
    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception
    
    user = get_user(db, username)
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    
    # Pydantic 모델로 변환하여 반환
    return User.model_validate(user)


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """현재 활성화된 사용자 (추가 체크용)"""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
