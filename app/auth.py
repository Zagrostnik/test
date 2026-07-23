import os
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User

load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("auth_module")

# --- SAFE JWT ENGINE LOAD ---
try:
    from jose import JWTError, jwt
except ImportError:
    import jwt  # type: ignore
    JWTError = jwt.PyJWTError  # type: ignore

# --- CONFIG VALIDATION & FALLBACKS ---
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()
IS_PRODUCTION = ENVIRONMENT in ("production", "prod")

SECRET_KEY = os.getenv("SECRET_KEY")
UNSAFE_DEFAULTS = {
    "",
    "admin",
    "password",
    "123456",
    "fallback-secret-key-for-dev-only-change-in-prod",
    "super_secret_admin_token_2026",
    "change_me",
    "secret",
}

# Строгая проверка только для SECRET_KEY
if not SECRET_KEY or SECRET_KEY.lower() in UNSAFE_DEFAULTS:
    if IS_PRODUCTION:
        raise RuntimeError(
            "[CRITICAL] SECRET_KEY не задан или небезопасен в продакшене!"
        )
    logger.warning("[SECURITY WARNING] SECRET_KEY не задан. Сгенерирован временный ключ для DEV.")
    SECRET_KEY = secrets.token_hex(32)

ADMIN_USER_ENV = os.getenv("ADMIN_USER", "admin")
ADMIN_PASSWORD_ENV = os.getenv("ADMIN_PASSWORD")

# Обработка отсутствующего или слабого ADMIN_PASSWORD без обвала импорта
if not ADMIN_PASSWORD_ENV or ADMIN_PASSWORD_ENV.lower() in UNSAFE_DEFAULTS:
    TEMP_ADMIN_PASSWORD = secrets.token_urlsafe(16)
    logger.warning(
        "\n====================================================================\n"
        "[SECURITY WARNING] ADMIN_PASSWORD не задан или небезопасен в .env!\n"
        f"Сгенерирован временный пароль админа для DEV: {TEMP_ADMIN_PASSWORD}\n"
        "====================================================================\n"
    )
    ADMIN_PASSWORD_ENV = TEMP_ADMIN_PASSWORD

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8  # 8 часов
ADMIN_COOKIE_NAME = "admin_session"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

router = APIRouter(prefix="/api/auth", tags=["Auth"])


class LoginSchema(BaseModel):
    username: str
    password: str


# --- HELPER FUNCTIONS ---
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta if expires_delta else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


# --- DEPENDENCIES ---
async def get_current_admin_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme)
) -> dict:
    jwt_token = request.cookies.get(ADMIN_COOKIE_NAME)

    if not jwt_token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            jwt_token = auth_header.split(" ")[1]
        elif token:
            jwt_token = token

    if jwt_token:
        try:
            payload = decode_access_token(jwt_token)
            username: str = payload.get("sub")
            if username:
                return {"username": username, "is_admin": True}
        except JWTError:
            pass

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Необходима авторизация",
        headers={"WWW-Authenticate": "Bearer"},
    )


def verify_admin_cookie(request: Request) -> bool:
    session_token = request.cookies.get(ADMIN_COOKIE_NAME)
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Необходима авторизация"
        )
    try:
        payload = decode_access_token(session_token)
        if not payload.get("sub"):
            raise HTTPException(status_code=401, detail="Недействительный токен")
    except JWTError:
        raise HTTPException(status_code=401, detail="Токен истек или невалиден")
    return True


# --- ROUTERS ---
@router.post("/login")
async def login(
    data: LoginSchema,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    authenticated = False
    username_clean = data.username.strip()

    # 1. Попытка аутентификации через модель User в БД
    try:
        stmt = select(User).where(User.username == username_clean)
        res = await db.execute(stmt)
        user = res.scalars().first()

        if user and user.password_hash:
            if verify_password(data.password, user.password_hash):
                authenticated = True
    except Exception:
        pass

    # 2. Fallback на ENV-переменные
    if not authenticated:
        is_user_ok = secrets.compare_digest(
            username_clean.encode("utf8"), ADMIN_USER_ENV.encode("utf8")
        )
        is_pass_ok = secrets.compare_digest(
            data.password.encode("utf8"), ADMIN_PASSWORD_ENV.encode("utf8")
        )
        if is_user_ok and is_pass_ok:
            authenticated = True

    if not authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль"
        )

    # 3. Выдача JWT в Cookie
    access_token = create_access_token(data={"sub": username_clean, "role": "admin"})

    response.set_cookie(
        key=ADMIN_COOKIE_NAME,
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=IS_PRODUCTION,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

    return {"status": "ok", "access_token": access_token, "token_type": "bearer"}


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(ADMIN_COOKIE_NAME)
    return {"status": "ok"}