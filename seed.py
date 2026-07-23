import asyncio
import sys
from app.database import AsyncSessionLocal
from app.models import Product


TEST_PRODUCTS = [
    # --- КАТЕГОРИЯ: ТОРТЫ ---
    {
        "title": "Шоколадный с вишней",
        "category": "Торты",
        "price": 2800.0,
        "weight_g": 1200,
        "filling": "Шоколадный бисквит, сочная вишня, крем-чиз",
        "description": "Насыщенный шоколадный вкус с приятной вишневой кислинкой и нежным сливочным кремом.",
        "image_url": "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=600&q=80",
        "is_available": True,
    },
    {
        "title": "Красный Бархат",
        "category": "Торты",
        "price": 3100.0,
        "weight_g": 1500,
        "filling": "Бисквит 'Красный бархат', малиновое конфи, крем на основе маскарпоне",
        "description": "Классика кондитерского искусства с бархатистыми коржами и ярким малиновым акцентом.",
        "image_url": "https://images.unsplash.com/photo-1586985289688-ca3cf47d3e6e?w=600&q=80",
        "is_available": True,
    },
    {
        "title": "Фисташка-Малина",
        "category": "Торты",
        "price": 3400.0,
        "weight_g": 1300,
        "filling": "Фисташковый бисквит, малиновый мусс, фисташковый крем-чиз",
        "description": "Изысканное сочетание натуральной фисташковой пасты и свежего малинового мусса.",
        "image_url": "https://images.unsplash.com/photo-1565958011703-44f9829ba187?w=600&q=80",
        "is_available": True,
    },
    {
        "title": "Морковный с карамелью",
        "category": "Торты",
        "price": 2700.0,
        "weight_g": 1400,
        "filling": "Пряный морковный бисквит с грецким орехом, домашняя соленая карамель",
        "description": "Ароматные пряные коржи с добавлением корицы, мускатного ореха и хрустящих орехов.",
        "image_url": "https://images.unsplash.com/photo-1621303837174-89787a7d4729?w=600&q=80",
        "is_available": True,
    },
    
    # --- КАТЕГОРИЯ: БЕНТО ---
    {
        "title": "Клубничный Бенто",
        "category": "Бенто",
        "price": 1300.0,
        "weight_g": 450,
        "filling": "Ванильный бисквит, клубничный конфитюр, крем-чиз",
        "description": "Мини-торт на 1-2 персоны в экологичном боксе с ложкой и свечкой.",
        "image_url": "https://images.unsplash.com/photo-1535141192574-5d4897c13136?w=600&q=80",
        "is_available": True,
    },
    {
        "title": "Бенто 'Сникерс'",
        "category": "Бенто",
        "price": 1400.0,
        "weight_g": 500,
        "filling": "Шоколадный бисквит, тягучая карамель, арахис, нуга",
        "description": "Сытный мини-торт со вкусом любимого батончика.",
        "image_url": "https://images.unsplash.com/photo-1571115177098-24ec42ed204d?w=600&q=80",
        "is_available": True,
    },
    {
        "title": "Манго-Страстоцвет Бенто",
        "category": "Бенто",
        "price": 1350.0,
        "weight_g": 450,
        "filling": "Ванильный бисквит, кули из манго и маракуйи",
        "description": "Яркий тропический вкус с легкой кислинкой маракуйи.",
        "image_url": "https://images.unsplash.com/photo-1542826438-bd32f43d626f?w=600&q=80",
        "is_available": True,
    },

    # --- КАТЕГОРИЯ: КАПКЕЙКИ ---
    {
        "title": "Набор капкейков 'Ваниль-Малина' (4 шт)",
        "category": "Капкейки",
        "price": 1000.0,
        "weight_g": 400,
        "filling": "Малиновый центр, шапочка из сливочного крем-чиза",
        "description": "Нежные ванильные кексы с сочной начинкой из спелой малины.",
        "image_url": "https://images.unsplash.com/photo-1587314168485-3236d6710814?w=600&q=80",
        "is_available": True,
    },
    {
        "title": "Шоколадно-карамельные капкейки (6 шт)",
        "category": "Капкейки",
        "price": 1500.0,
        "weight_g": 600,
        "filling": "Соленая карамель, шоколадный крем",
        "description": "Шоколадная основа с жидким карамельным центром и кремовой шапочкой.",
        "image_url": "https://images.unsplash.com/photo-1550617931-e17a7b70dce2?w=600&q=80",
        "is_available": True,
    },
    {
        "title": "Ягодный сет капкейков (9 шт)",
        "category": "Капкейки",
        "price": 2200.0,
        "weight_g": 900,
        "filling": "Микс: черника, клубника, малина",
        "description": "Большой набор капкейков с ассорти ягодных начинок. Отлично для компании.",
        "image_url": "https://images.unsplash.com/photo-1576618148400-f54bed99fcfd?w=600&q=80",
        "is_available": True,
    },

    # --- КАТЕГОРИЯ: ДЕСЕРТЫ / НАБОРЫ ---
    {
        "title": "Набор макарон Ассорти (8 шт)",
        "category": "Десерты",
        "price": 1200.0,
        "weight_g": 250,
        "filling": "Фисташка, соленая карамель, дорблю-груша, манго-маракуйя",
        "description": "Французские десерты на миндальной муке с ганашами на премиальном шоколаде.",
        "image_url": "https://images.unsplash.com/photo-1569864358642-9d1684040f43?w=600&q=80",
        "is_available": True,
    },
    {
        "title": "Трайфлы 'Черничный чизкейк' (4 шт)",
        "category": "Десерты",
        "price": 1400.0,
        "weight_g": 500,
        "filling": "Песочная крошка, черничное соусе, крем-чиз",
        "description": "Порционные порции порционного чизкейка в прозрачных стаканчиках.",
        "image_url": "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=600&q=80",
        "is_available": True,
    },
]


async def seed_data():
    async with AsyncSessionLocal() as session:
        async with session.begin():
            for prod_data in TEST_PRODUCTS:
                product = Product(**prod_data)
                session.add(product)
        await session.commit()
    print(f"[Успех] База данных заполнена! Добавлено товаров: {len(TEST_PRODUCTS)}")


if __name__ == "__main__":
    try:
        asyncio.run(seed_data())
    except Exception as e:
        print(f"[Ошибка при сидинге]: {e}")
        sys.exit(1)