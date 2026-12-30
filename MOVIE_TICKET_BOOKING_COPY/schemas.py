
"""
Pydantic schemas for movie-related API operations.

This module defines request validation
and response serialization for movie data.
"""

from pydantic import BaseModel, ConfigDict, Field
from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field
from datetime import date, time

from typing import List
from datetime import datetime
from pydantic import EmailStr

class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str

    model_config = ConfigDict(from_attributes=True)
# ======================MOVIE-RESPONSE====================
class MovieCreate(BaseModel):
    """
    Schema for receiving new movie details.

    Attributes:
        title: Name of the movie.
        description: Optional movie description.
        duration: Duration in minutes.
        language: Language of the movie.
        release_date: Release date of the movie.
    """

    title: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    duration: int = Field(gt=0)
    language: str = Field(min_length=1, max_length=50)
    release_date: date


class MovieResponse(BaseModel):
    """
    Schema for returning movie details to the client.
    """

    id: int
    title: str
    description: Optional[str]
    duration: int
    language: str
    release_date: date

    model_config = ConfigDict(from_attributes=True)

# ===============THEATER-RESPONSE=================================

class TheaterCreate(BaseModel):
    """
    Schema for receiving new theater details.
    """

    name: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=250)
    phone: str = Field(min_length=5, max_length=15)


class TheaterResponse(BaseModel):
    """
    Schema for returning theater details.
    """

    id: int
    name: str
    location: str
    address: str
    phone: str

    model_config = ConfigDict(from_attributes=True)

# ===========================SHOW RESPONSE====================

class ShowCreate(BaseModel):
    """
    Schema for receiving new movie show details.
    """

    movie_id: int = Field(gt=0)
    theater_id: int = Field(gt=0)
    show_date: date
    show_time: time
    ticket_price: float = Field(gt=0)


class ShowResponse(BaseModel):
    """
    Schema for returning movie show details.
    """

    id: int
    movie_id: int
    theater_id: int
    show_date: date
    show_time: time
    ticket_price: float

    model_config = ConfigDict(from_attributes=True)


class ShowSeatCreate(BaseModel):
    """
    Schema for creating a seat for a movie show.
    """

    show_id: int = Field(gt=0)
    seat_number: str = Field(min_length=1, max_length=10)


class ShowSeatResponse(BaseModel):
    """
    Schema for returning seat details.
    """

    id: int
    show_id: int
    seat_number: str
    status: str

    model_config = ConfigDict(from_attributes=True)
# =======================SEAT BOOKING===================
class BookingCreate(BaseModel):
    """
    Schema for receiving customer booking details.

    Attributes:
        show_id: ID of the selected movie show.
        customer_name: Name of the customer.
        email: Customer email address.
        seat_ids: List of selected seat IDs.
    """

    show_id: int = Field(gt=0)
    customer_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    seat_ids: List[int] = Field(min_length=1)

# ===============================BOOKING RESPONSE===========================
class BookingResponse(BaseModel):
    """
    Schema for returning booking details to the customer.
    """

    id: int
    show_id: int
    customer_name: str
    email: EmailStr
    total_amount: float
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)    

class BookingSeatResponse(BaseModel):
    """
    Schema for returning the seats associated with a booking.
    """

    id: int
    booking_id: int
    seat_id: int

    model_config = ConfigDict(from_attributes=True)   

# ===============payment====================
class PaymentCreate(BaseModel):
    """
    Schema for receiving payment details.

    Attributes:
        booking_id: ID of the booking for which payment is made.
    """

    booking_id: int = Field(gt=0)     

class PaymentResponse(BaseModel):
    """
    Schema for returning payment details.
    """

    id: int
    booking_id: int
    amount: float
    status: str
    transaction_id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# ----------------------------payment fail handling---------------------
# class PaymentCreate(BaseModel):
    """
    Schema for receiving payment details.

    Attributes:
        booking_id: ID of the booking.
        payment_success: Simulated payment result.
    """

    booking_id: int = Field(gt=0)
    payment_success: bool
    
class PaymentWebhook(BaseModel):
    """
    Schema for receiving payment gateway webhook data.
    """

    transaction_id: str
    payment_status: str            