import os
import uuid
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.auth import get_current_admin_user
from app.database import get_db
from app.models import Product

logger = logging.getLogger("admin_router")

router = APIRouter(prefix="/api/admin", tags=["Admin"])

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "static/uploads")).resolve()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def _save_file_sync(file_path: Path, content: bytes) -> None:
    """Синхронная запись файла на диск (для выполнения в threadpool)."""
    with open(file_path, "wb") as f:
        f.write(content)


def _delete_file_safely(relative_url: str) -> None:
    """Безопасная очистка файла с проверкой Path Traversal."""
    if not relative_url:
        return

    clean_path = relative_url.lstrip("/")
    target_path = (Path.cwd() / clean_path).resolve()

    # Проверка, что итоговый путь находится внутри разрешенной папки загрузок
    if UPLOAD_DIR in target_path.parents or target_path.parent == UPLOAD_DIR:
        if target_path.is_file():
            try:
                target_path.unlink()
            except OSError as e:
                logger.warning(f"[Admin] Не удалось удалить файл {target_path}: {e}")


@router.get("/products")
async def get_admin_products(
    db: AsyncSession = Depends(get_db),
    _admin: dict = Depends(get_current_admin_user)
):
    stmt = select(Product).order_by(Product.id.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/products", status_code=status.HTTP_201_CREATED)
async def create_product(
    title: str = Form(...),
    category: str = Form(...),
    price: float = Form(...),
    weight_g: int = Form(...),
    filling: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    is_available: str = Form("true"),
    image: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
    _admin: dict = Depends(get_current_admin_user)
):
    is_avail_bool = is_available.strip().lower() in ("true", "1", "on", "yes")
    image_url = None

    if image and image.filename:
        file_ext = Path(image.filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Неподдерживаемый формат. Допустимы: {', '.join(ALLOWED_EXTENSIONS)}"
            )

        filename = f"{uuid.uuid4().hex}{file_ext}"
        file_path = UPLOAD_DIR / filename

        content = await image.read()
        await run_in_threadpool(_save_file_sync, file_path, content)

        # Формируем относительный URL
        image_url = f"/static/uploads/{filename}"

    new_product = Product(
        title=title,
        category=category,
        price=price,
        weight_g=weight_g,
        filling=filling,
        description=description,
        is_available=is_avail_bool,
        image_url=image_url
    )

    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)

    return new_product


@router.put("/products/{product_id}")
async def update_product(
    product_id: int,
    title: str = Form(...),
    category: str = Form(...),
    price: float = Form(...),
    weight_g: int = Form(...),
    filling: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    is_available: str = Form("true"),
    image: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
    _admin: dict = Depends(get_current_admin_user)
):
    stmt = select(Product).where(Product.id == product_id)
    result = await db.execute(stmt)
    product = result.scalars().first()

    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    product.title = title
    product.category = category
    product.price = price
    product.weight_g = weight_g
    product.filling = filling
    product.description = description
    product.is_available = is_available.strip().lower() in ("true", "1", "on", "yes")

    # Если передана новая картинка — старую удаляем
    if image and image.filename:
        file_ext = Path(image.filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Неподдерживаемый формат. Допустимы: {', '.join(ALLOWED_EXTENSIONS)}"
            )

        if product.image_url:
            _delete_file_safely(product.image_url)

        filename = f"{uuid.uuid4().hex}{file_ext}"
        file_path = UPLOAD_DIR / filename

        content = await image.read()
        await run_in_threadpool(_save_file_sync, file_path, content)

        product.image_url = f"/static/uploads/{filename}"

    await db.commit()
    await db.refresh(product)
    return product


@router.delete("/products/{product_id}")
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    _admin: dict = Depends(get_current_admin_user)
):
    stmt = select(Product).where(Product.id == product_id)
    result = await db.execute(stmt)
    product = result.scalars().first()

    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    if product.image_url:
        _delete_file_safely(product.image_url)

    await db.delete(product)
    await db.commit()

    return {"status": "ok", "message": f"Товар {product_id} успешно удален"}