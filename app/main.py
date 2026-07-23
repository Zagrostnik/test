import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import engine, Base
from app.routers import products, admin, orders
from app.auth import router as auth_router, verify_admin_cookie

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("main")

# Гарантируем наличие директорий
STATIC_DIR = "static"
UPLOADS_DIR = os.path.join(STATIC_DIR, "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # DDL авто-создание таблиц для dev-режима (в prod переносим на Alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("[App Startup] Таблицы БД проверены / созданы.")
    yield
    await engine.dispose()
    logger.info("[App Shutdown] Соединения с БД закрыты.")


app = FastAPI(
    title="Pastry Shop API & Storefront",
    description="Full-stack кондитерский магазин на FastAPI + Jinja2/REST",
    version="1.0.0",
    lifespan=lifespan
)

# CORS политика
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В проде заменить на конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение статики и шаблонов
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory="templates")

# Регистрация API Роутеров
app.include_router(auth_router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(admin.router)


# --- HTML SSR Страницы ---

@app.get("/", summary="Главная страница / О нас")
async def about_page(request: Request):
    return templates.TemplateResponse(request=request, name="about.html")


@app.get("/catalog", summary="Каталог кондитерских изделий")
async def catalog_page(request: Request):
    return templates.TemplateResponse(request=request, name="catalog.html")


@app.get("/login", summary="Страница входа в админ-панель")
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")


@app.get("/admin", summary="Дашборд администратора")
async def admin_page(request: Request):
    try:
        verify_admin_cookie(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    return templates.TemplateResponse(request=request, name="admin.html")


# --- Глобальные обработчики ошибок ---

@app.exception_handler(404)
async def custom_404_handler(request: Request, exc: HTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse(
            status_code=404,
            content={"detail": "API эндпоинт не найден"}
        )
    return templates.TemplateResponse(request=request, name="about.html", status_code=404)