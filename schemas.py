from datetime import date, time, datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, model_validator


class TableResponse(BaseModel):
    id: int
    table_number: int
    zone: str
    seats: int
    shape: str
    svg_x: int
    svg_y: int
    status: str  # "free" або "booked"

    class Config:
        from_attributes = True


class BookingCreate(BaseModel):
    table_id: int
    guest_name: str = Field(..., min_length=2, max_length=100)
    guest_phone: str = Field(..., min_length=6, max_length=25)
    guests_count: int = Field(..., ge=1, le=12)
    booking_date: date
    start_time: time
    end_time: time
    comment: Optional[str] = None
    preorder_items: Optional[str] = None  # Опціональне попереднє замовлення страв

    @model_validator(mode="after")
    def validate_time_interval(self):
        if self.end_time <= self.start_time:
            raise ValueError("Час завершення бронювання має бути пізнішим за час початку.")
        return self


class OrderUpdate(BaseModel):
    items_description: str
    total_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    order_status: str = "draft"  # draft, preparing, served, paid


class BookingAdminUpdate(BaseModel):
    status: Optional[str] = None  # confirmed, seated, completed, cancelled
    order: Optional[OrderUpdate] = None


class AdminAuth(BaseModel):
    password: str
