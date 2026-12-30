"""
Movie model for the Online Movie Ticket Booking System.
This module defines the structure of the Movie database table.
"""

from sqlalchemy import Column, Integer, String, Text, Date
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="USER")


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(128), nullable=False, unique=True, index=True)
    user_id = Column(Integer, nullable=False)

# =============================MOVIES==============================
class Movie(Base):
    """
    Represents a movie in the movie booking system.

    Attributes:
        id: Unique identifier for each movie.
        title: Name of the movie.
        description: Short description of the movie.
        duration: Duration of the movie in minutes.
        language: Language of the movie.
        release_date: Official release date of the movie.
    """

    __tablename__ = "movies"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    duration = Column(Integer, nullable=False)
    language = Column(String(50), nullable=False)
    release_date = Column(Date, nullable=False)


"""
Theater model for the Online Movie Ticket Booking System.

This model defines the structure of the Theater database table.
"""

# ========================THEATER===============================
from sqlalchemy import Column, Integer, String
from database import Base

class Theater(Base):
    """
    Represents a theater in the movie booking system.

    Attributes:
        id: Unique identifier of the theater.
        name: Name of the theater.
        location: City or place where the theater is located.
        address: Complete address of the theater.
        phone: Contact number of the theater.
    """

    __tablename__ = "theaters"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    location = Column(String(100), nullable=False)
    address = Column(String(250), nullable=False)
    phone = Column(String(15), nullable=False)

# ======================Show Model=================================
from sqlalchemy import Column, Integer, String, Text, Date, ForeignKey, Time, Float

class Show(Base):
    """
    Represents a movie screening scheduled at a theater.

    Attributes:
        id: Unique identifier of the show.
        movie_id: ID of the movie being screened.
        theater_id: ID of the theater.
        show_date: Date of the screening.
        show_time: Starting time of the screening.
        ticket_price: Price of one ticket.
    """

    __tablename__ = "shows"

    id = Column(Integer, primary_key=True, index=True)

    movie_id = Column(Integer, ForeignKey("movies.id"), nullable=False)

    theater_id = Column(Integer, ForeignKey("theaters.id"), nullable=False)

    show_date = Column(Date, nullable=False)

    show_time = Column(Time, nullable=False)

    ticket_price = Column(Float, nullable=False)

# ===========================SEAT CREATION==================================
from sqlalchemy import UniqueConstraint


class ShowSeat(Base):
    """
    Represents an individual seat for a movie show.

    Attributes:
        id: Unique identifier of the seat record.
        show_id: ID of the associated movie show.
        seat_number: Seat number such as A1 or A2.
        status: Current seat availability status.
    """

    __tablename__ = "show_seats"

    __table_args__ = (
        UniqueConstraint(
            "show_id",
            "seat_number",
            name="unique_seat_per_show"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    show_id = Column(
        Integer,
        ForeignKey("shows.id"),
        nullable=False
    )

    seat_number = Column(String(10), nullable=False)

    status = Column(
        String(20),
        nullable=False,
        default="AVAILABLE"
    )
# ==========================SEAT BOOKING==================
from sqlalchemy import DateTime
from datetime import datetime


class Booking(Base):
    """
    Represents a customer ticket booking.

    Attributes:
        id: Unique booking identifier.
        show_id: ID of the selected movie show.
        customer_name: Name of the customer.
        email: Customer email address.
        total_amount: Total booking amount.
        status: Current booking status.
        created_at: Date and time of booking.
    """

    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        nullable=True
    )

    show_id = Column(
        Integer,
        ForeignKey("shows.id"),
        nullable=False
    )

    customer_name = Column(String(100), nullable=False)

    email = Column(String(100), nullable=False)

    total_amount = Column(Float, nullable=False)

    status = Column(
        String(20),
        nullable=False,
        default="RESERVED"
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )


class BookingSeat(Base):
    """
    Connects a booking with its selected seats.

    Attributes:
        id: Unique booking-seat record ID.
        booking_id: Reference to the booking.
        seat_id: Reference to the selected show seat.
    """

    __tablename__ = "booking_seats"

    id = Column(Integer, primary_key=True, index=True)

    booking_id = Column(
        Integer,
        ForeignKey("bookings.id"),
        nullable=False
    )

    seat_id = Column(
        Integer,
        ForeignKey("show_seats.id"),
        nullable=False
    )
# =============================payment===========================
class Payment(Base):
    """
    Represents a payment made for a movie ticket booking.

    Attributes:
        id: Unique payment identifier.
        booking_id: ID of the associated booking.
        amount: Total payment amount.
        status: Current payment status.
        transaction_id: Unique payment transaction reference.
        created_at: Date and time of payment.
    """

    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    booking_id = Column(
        Integer,
        ForeignKey("bookings.id"),
        nullable=False
    )

    amount = Column(Float, nullable=False)

    status = Column(
        String(20),
        nullable=False,
        default="PENDING"
    )

    transaction_id = Column(
        String(100),
        nullable=False,
        unique=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )