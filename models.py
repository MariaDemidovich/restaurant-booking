from datetime import datetime
from sqlalchemy import Column, Integer, String, Date, Time, Numeric, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from database import Base


class Table(Base):
    __tablename__ = "tables"

    id = Column(Integer, primary_key=True, index=True)
    table_number = Column(Integer, unique=True, nullable=False)  # Номер столика (1..12)
    zone = Column(String(50), nullable=False)                   # 'Вікно', 'Основний зал', 'Тераса'
    seats = Column(Integer, nullable=False)                     # Місткість (2, 4, 6 осіб)
    shape = Column(String(20), default="rect")                  # 'rect' (прямокутний) або 'circle' (круглий)
    svg_x = Column(Integer, nullable=False)                     # Координата X на SVG-схемі
    svg_y = Column(Integer, nullable=False)                     # Координата Y на SVG-схемі

    bookings = relationship("Booking", back_populates="table", cascade="all, delete-orphan")


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    table_id = Column(Integer, ForeignKey("tables.id", ondelete="CASCADE"), nullable=False)
    guest_name = Column(String(100), nullable=False)
    guest_phone = Column(String(25), nullable=False)
    guests_count = Column(Integer, nullable=False)
    booking_date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    # Статуси: pending (очікує), confirmed (підтверджено), seated (гість у залі), completed (завершено), cancelled (скасовано)
    status = Column(String(20), default="confirmed", nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    table = relationship("Table", back_populates="bookings")
    order = relationship("Order", back_populates="booking", uselist=False, cascade="all, delete-orphan")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False)
    items_description = Column(Text, nullable=False)            # Перелік страв та напоїв
    total_amount = Column(Numeric(10, 2), default=0.00)         # Сума замовлення, грн
    # Статуси: draft (передзамовлення), preparing (готується), served (подано), paid (оплачено)
    order_status = Column(String(20), default="draft", nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    booking = relationship("Booking", back_populates="order")
