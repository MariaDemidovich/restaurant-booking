from database import engine, SessionLocal, Base
from models import Table


def seed_database():
    print("Створення таблиць у хмарній БД Neon...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if db.query(Table).count() > 0:
            print("Столики вже існують у базі. Пропускаємо наповнення.")
            return

        tables_data = [
            # Верхній ряд: біля панорамних вікон
            Table(table_number=1,  zone="Біля вікна",   seats=2, shape="circle", svg_x=185, svg_y=95),
            Table(table_number=2,  zone="Біля вікна",   seats=2, shape="circle", svg_x=365, svg_y=95),
            Table(table_number=3,  zone="Біля вікна",   seats=2, shape="circle", svg_x=545, svg_y=95),
            Table(table_number=4,  zone="Біля вікна",   seats=4, shape="rect",   svg_x=745, svg_y=95),

            # Основний зал: диванна зона зліва + центр
            Table(table_number=5,  zone="Основний зал", seats=6, shape="rect",   svg_x=120, svg_y=235),
            Table(table_number=6,  zone="Основний зал", seats=4, shape="rect",   svg_x=290, svg_y=265),
            Table(table_number=7,  zone="Основний зал", seats=4, shape="circle", svg_x=475, svg_y=265),
            Table(table_number=8,  zone="Основний зал", seats=6, shape="rect",   svg_x=685, svg_y=265),

            # Літня тераса (нижній ряд)
            Table(table_number=9,  zone="Тераса",       seats=2, shape="circle", svg_x=155, svg_y=512),
            Table(table_number=10, zone="Тераса",       seats=4, shape="rect",   svg_x=355, svg_y=512),
            Table(table_number=11, zone="Тераса",       seats=4, shape="rect",   svg_x=565, svg_y=512),
            Table(table_number=12, zone="Тераса",       seats=2, shape="circle", svg_x=765, svg_y=512),
        ]

        db.add_all(tables_data)
        db.commit()
        print("Успішно додано 12 столиків до бази даних!")
    except Exception as e:
        db.rollback()
        print(f"Помилка при наповненні бази: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
