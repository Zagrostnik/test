import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Order
from app.schemas import OrderCreate, OrderResponse

logger = logging.getLogger("orders_router")

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_data: OrderCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Создание нового заказа с валидацией входных данных.
    """
    if order_data.total_price <= 0 or not order_data.details or len(order_data.details) > 1000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Некорректные данные заказа: total_price должна быть больше 0, а details не должна быть пустой (максимум 1000 символов)."
        )

    try:
        db_order = Order(
            details=order_data.details,
            total_price=order_data.total_price
        )
        db.add(db_order)
        await db.commit()
        await db.refresh(db_order)

        logger.info(f"[Orders] Создан новый заказ ID: {db_order.id}")
        return db_order

    except Exception as e:
        await db.rollback()
        logger.error(f"[Orders Error] Ошибка при создании заказа: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не удалось оформить заказ. Попробуйте позже."
        )