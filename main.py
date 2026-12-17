import os
from datetime import date, time, datetime, timedelta
from typing import List, Optional
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session, joinedload

from database import get_db, engine, Base
import models
import schemas

load_dotenv()

# Створюємо папки для фронтенду, якщо їх ще немає, щоб сервер не впав при старті
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Restaurant Table Reservation API",
    description="REST API для інтерактивного бронювання столиків, керування залом та замовленнями",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin2026")


def verify_admin(x_admin_password: Optional[str] = Header(None)):
    """Проста перевірка пароля адміністратора через заголовок запиту."""
    if x_admin_password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Невірний пароль адміністратора")


# --- HTML-сторінки (підключимо шаблони на наступному кроці) ---

@app.get("/", response_class=HTMLResponse)
def guest_page(request: Request):
    index_path = os.path.join("templates", "index.html")
    if os.path.exists(index_path):
        return templates.TemplateResponse(request=request, name="index.html")
    return HTMLResponse("<h2>Сервер працює! Перейдіть на <a href='/docs'>/docs</a> для перевірки API.</h2>")


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    admin_path = os.path.join("templates", "admin.html")
    if os.path.exists(admin_path):
        return templates.TemplateResponse(request=request, name="admin.html")
    return HTMLResponse("<h2>Сторінка адміністратора ще в розробці.</h2>")


# --- REST API для гостей ---

@app.get("/api/tables", response_model=List[schemas.TableResponse], tags=["Гість"])
def get_tables_status(
    booking_date: date,
    start_time: time,
    end_time: Optional[time] = None,
    db: Session = Depends(get_db),
):
    """
    Повертає всі столики залу зі статусом 'free' або 'booked' на обрану дату й інтервал часу.
    Якщо end_time не передано, беремо стандартну тривалість візиту 2 години.
    """
    if end_time is None:
        dt_start = datetime.combine(booking_date, start_time)
        dt_end = dt_start + timedelta(hours=2)
        end_time = dt_end.time()

    tables = db.query(models.Table).order_by(models.Table.table_number).all()

    # Знаходимо всі активні бронювання на цю дату, які перетинаються з обраним часом
    overlapping_bookings = (
        db.query(models.Booking)
        .filter(
            models.Booking.booking_date == booking_date,
            models.Booking.status.in_(["pending", "confirmed", "seated"]),
            models.Booking.start_time < end_time,
            models.Booking.end_time > start_time,
        )
        .all()
    )
    booked_table_ids = {b.table_id for b in overlapping_bookings}

    result = []
    for t in tables:
        status = "booked" if t.id in booked_table_ids else "free"
        result.append(
            schemas.TableResponse(
                id=t.id,
                table_number=t.table_number,
                zone=t.zone,
                seats=t.seats,
                shape=t.shape,
                svg_x=t.svg_x,
                svg_y=t.svg_y,
                status=status,
            )
        )
    return result


@app.post("/api/bookings", tags=["Гість"])
def create_booking(booking_data: schemas.BookingCreate, db: Session = Depends(get_db)):
    """
    Транзакційне створення бронювання із захистом від подвійного бронювання (блокування рядка столика).
    """
    try:
        # Блокуємо запис столика на час транзакції, щоб два одночасні запити не пройшли паралельно
        table = (
            db.query(models.Table)
            .filter(models.Table.id == booking_data.table_id)
            .with_for_update()
            .first()
        )
        if not table:
            raise HTTPException(status_code=404, detail="Обраний столик не знайдено")

        if booking_data.guests_count > table.seats:
            raise HTTPException(
                status_code=400,
                detail=f"Столик №{table.table_number} розрахований максимум на {table.seats} осіб",
            )

        # Повторна перевірка перетину інтервалів усередині транзакції
        conflict = (
            db.query(models.Booking)
            .filter(
                models.Booking.table_id == booking_data.table_id,
                models.Booking.booking_date == booking_data.booking_date,
                models.Booking.status.in_(["pending", "confirmed", "seated"]),
                models.Booking.start_time < booking_data.end_time,
                models.Booking.end_time > booking_data.start_time,
            )
            .first()
        )
        if conflict:
            raise HTTPException(
                status_code=409,
                detail="На жаль, цей столик щойно забронювали на вказаний час. Оберіть інший.",
            )

        new_booking = models.Booking(
            table_id=booking_data.table_id,
            guest_name=booking_data.guest_name,
            guest_phone=booking_data.guest_phone,
            guests_count=booking_data.guests_count,
            booking_date=booking_data.booking_date,
            start_time=booking_data.start_time,
            end_time=booking_data.end_time,
            status="confirmed",
            comment=booking_data.comment,
        )
        db.add(new_booking)
        db.flush()  # Отримуємо id створеної броні до фінального коміту

        # Якщо гість вказав попереднє замовлення страв — створюємо запис у таблиці orders
        if booking_data.preorder_items and booking_data.preorder_items.strip():
            new_order = models.Order(
                booking_id=new_booking.id,
                items_description=booking_data.preorder_items.strip(),
                total_amount=0,
                order_status="draft",
            )
            db.add(new_order)

        db.commit()
        db.refresh(new_booking)

        return {
            "message": "Бронювання успішно підтверджено!",
            "booking_id": new_booking.id,
            "table_number": table.table_number,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Внутрішня помилка сервера: {str(e)}")


# --- REST API для адміністратора ---

@app.post("/api/admin/login", tags=["Адміністратор"])
def admin_login(auth: schemas.AdminAuth):
    if auth.password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Невірний пароль")
    return {"status": "ok"}


@app.get("/api/admin/bookings", tags=["Адміністратор"], dependencies=[Depends(verify_admin)])
def get_all_bookings(booking_date: Optional[date] = None, db: Session = Depends(get_db)):
    """Повертає журнал бронювань разом із інформацією про столик та замовлення."""
    query = db.query(models.Booking).options(
        joinedload(models.Booking.table),
        joinedload(models.Booking.order),
    )
    if booking_date:
        query = query.filter(models.Booking.booking_date == booking_date)

    bookings = query.order_by(models.Booking.booking_date.desc(), models.Booking.start_time.asc()).all()

    return [
        {
            "id": b.id,
            "table_id": b.table_id,
            "table_number": b.table.table_number,
            "zone": b.table.zone,
            "guest_name": b.guest_name,
            "guest_phone": b.guest_phone,
            "guests_count": b.guests_count,
            "booking_date": str(b.booking_date),
            "start_time": b.start_time.strftime("%H:%M"),
            "end_time": b.end_time.strftime("%H:%M"),
            "status": b.status,
            "comment": b.comment,
            "order": {
                "id": b.order.id,
                "items_description": b.order.items_description,
                "total_amount": float(b.order.total_amount),
                "order_status": b.order.order_status,
            }
            if b.order
            else None,
        }
        for b in bookings
    ]


@app.patch("/api/admin/bookings/{booking_id}", tags=["Адміністратор"], dependencies=[Depends(verify_admin)])
def update_booking_and_order(
    booking_id: int,
    payload: schemas.BookingAdminUpdate,
    db: Session = Depends(get_db),
):
    """Оновлення статусу броні та адміністрування замовлення по столику."""
    booking = db.query(models.Booking).filter(models.Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Бронювання не знайдено")

    if payload.status:
        booking.status = payload.status

    if payload.order:
        if booking.order:
            booking.order.items_description = payload.order.items_description
            booking.order.total_amount = payload.order.total_amount
            booking.order.order_status = payload.order.order_status
        else:
            new_order = models.Order(
                booking_id=booking.id,
                items_description=payload.order.items_description,
                total_amount=payload.order.total_amount,
                order_status=payload.order.order_status,
            )
            db.add(new_order)

    db.commit()
    return {"message": "Дані успішно оновлено"}