import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database import get_db
from app.models import Product
from app.schemas import ProductResponse

logger = logging.getLogger("products_router")

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=List[ProductResponse])
async def get_products(
    category: Optional[str] = Query(None, description="Фильтрация по категории"),
    max_price: Optional[float] = Query(None, ge=0, description="Максимальная цена"),
    max_weight: Optional[int] = Query(None, ge=0, description="Максимальный вес в граммах"),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение каталога активных товаров с фильтрацией.
    """
    stmt = (
        select(Product)
        .where(Product.is_available.is_(True))
        .order_by(Product.id.desc())
    )

    if category and category.strip() and category != "Все":
        stmt = stmt.where(Product.category == category.strip())

    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)

    if max_weight is not None:
        stmt = stmt.where(Product.weight_g <= max_weight)

    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product_by_id(
    product_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Получение детальной информации о конкретном товаре.
    """
    stmt = select(Product).where(Product.id == product_id, Product.is_available.is_(True))
    result = await db.execute(stmt)
    product = result.scalars().first()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Товар не найден или недоступен"
        )

    return product