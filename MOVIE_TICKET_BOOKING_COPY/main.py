"""
Main module for the Online Movie Ticket Booking System.
This module initializes the FastAPI application
and defines the basic API endpoints.
"""

from pathlib import Path
import hashlib
import hmac
import os
import secrets

from fastapi import Cookie, FastAPI, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from database import Base, engine, get_db
import models
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
import schemas

# Create FastAPI application
app = FastAPI(
    title="Online Movie Ticket Booking System",
    description="API for managing movies, theaters, shows and ticket bookings.",
    version="1.0.0"
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def prevent_frontend_caching(request: Request, call_next):
    response = await call_next(request)
    if (
        request.url.path == "/"
        or request.url.path in {"/login", "/dashboard", "/admin", "/user"}
        or request.url.path.startswith("/static/")
    ):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        salt, stored_digest = password_hash.split("$", 1)
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt.encode(), 100_000
        ).hex()
        return hmac.compare_digest(candidate, stored_digest)
    except (ValueError, AttributeError):
        return False


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    session_token: str | None = Cookie(default=None, alias="cinebook_session"),
):
    token = session_token or request.cookies.get("cinebook_session")
    if not token:
        raise HTTPException(status_code=401, detail="Please log in")

    session = db.query(models.UserSession).filter(
        models.UserSession.token == token
    ).first()
    if not session:
        raise HTTPException(status_code=401, detail="Session expired")

    user = db.query(models.User).filter(models.User.id == session.user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_admin(user: models.User = Depends(get_current_user)):
    if user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user


@app.on_event("startup")
def initialize_auth():
    db = next(get_db())
    try:
        db.execute(text(
            "ALTER TABLE bookings ADD COLUMN user_id INTEGER"
        ))
        db.commit()
    except Exception:
        db.rollback()

    admin_email = os.getenv("CINEBOOK_ADMIN_EMAIL", "admin@cinebook.com").lower()
    admin_password = os.getenv("CINEBOOK_ADMIN_PASSWORD", "admin123")
    admin = db.query(models.User).filter(models.User.email == admin_email).first()
    if not admin:
        admin = models.User(
            name="CineBook Admin",
            email=admin_email,
            password_hash=hash_password(admin_password),
            role="ADMIN",
        )
        db.add(admin)
        db.commit()
    else:
        admin.password_hash = hash_password(admin_password)
        admin.role = "ADMIN"
        db.commit()
    db.close()

# Create all database tables
Base.metadata.create_all(bind=engine)

@app.get("/")
def home():
    """Send every first visit to the login page."""
    return RedirectResponse(url="/login")


@app.get("/login")
def login_page():
    """Serve the authentication page."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/dashboard")
def dashboard_page():
    """Serve the authenticated application."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/admin")
def admin_page():
    """Serve the admin application page."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/user")
def user_page():
    """Serve the authenticated user application page."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health_check():
    """
    Check whether the API application is running.
    Returns:
        dict: Application health status.
    """
    return {
        "status": "API is running successfully"
    }


@app.post("/auth/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: schemas.UserCreate,
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    existing = db.query(models.User).filter(models.User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    user = models.User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role="USER",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@app.post("/auth/login", response_model=schemas.UserResponse)
def login_user(
    payload: schemas.LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = secrets.token_urlsafe(48)
    db.add(models.UserSession(token=token, user_id=user.id))
    db.commit()
    response.set_cookie(
        "cinebook_session",
        token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )
    return user


@app.post("/auth/logout")
def logout_user(
    response: Response,
    db: Session = Depends(get_db),
    session_token: str | None = Cookie(default=None, alias="cinebook_session"),
):
    if session_token:
        db.query(models.UserSession).filter(
            models.UserSession.token == session_token
        ).delete()
        db.commit()
    response.delete_cookie("cinebook_session")
    return {"message": "Logged out successfully"}


@app.get("/auth/me", response_model=schemas.UserResponse)
def get_authenticated_user(user: models.User = Depends(get_current_user)):
    return user

from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi import Depends
from database import get_db
@app.get("/db-check")
def database_check(db: Session = Depends(get_db)):
    """
    Check whether the SQLite database connection is working.

    Args:
        db (Session): Database session provided by FastAPI.

    Returns:
        dict: Database connection status.
    """

    db.execute(text("SELECT 1"))

    return {
        "message": "Database connected successfully"
    }

# ---------------ADD MOVIES--------------------
@app.post(
    "/movies/",
    response_model=schemas.MovieResponse,
    status_code=status.HTTP_201_CREATED
)
def create_movie(
    movie: schemas.MovieCreate,
    db: Session = Depends(get_db),
    _admin: models.User = Depends(require_admin),
):
    """
    Add a new movie to the database.

    Args:
        movie: Movie details received from the client.
        db: Database session.

    Returns:
        Movie: The newly created movie details.
    """

    new_movie = models.Movie(
        title=movie.title,
        description=movie.description,
        duration=movie.duration,
        language=movie.language,
        release_date=movie.release_date
    )

    db.add(new_movie)
    db.commit()
    db.refresh(new_movie)

    return new_movie

# ------------------VIEW ALL MOVIES----------------------------
@app.get("/movies/", response_model=list[schemas.MovieResponse])
def get_all_movies(db: Session = Depends(get_db)):
    """
    Retrieve all movies from the database.

    Args:
        db: Database session.

    Returns:
        list: List of all available movies.
    """

    movies = db.query(models.Movie).all()

    return movies

# -------------------------VIEW A SPECIFIC MOVIE-----------------------------
@app.get("/movies/{movie_id}", response_model=schemas.MovieResponse)
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    """
    Retrieve a specific movie using its ID.

    Args:
        movie_id: Unique ID of the movie.
        db: Database session.

    Returns:
        Movie: Details of the requested movie.

    Raises:
        HTTPException: If the movie is not found.
    """

    movie = db.query(models.Movie).filter(
        models.Movie.id == movie_id
    ).first()

    if movie is None:
        raise HTTPException(
            status_code=404,
            detail="Movie not found"
        )

    return movie


# ========================THEATERS============================
# ----------------ADD THEATERS----------------------------------
@app.post(
    "/theaters/",
    response_model=schemas.TheaterResponse,
    status_code=status.HTTP_201_CREATED
)
def create_theater(
    theater: schemas.TheaterCreate,
    db: Session = Depends(get_db),
    _admin: models.User = Depends(require_admin),
):
    """
    Add a new theater to the database.

    Args:
        theater: Theater details received from the client.
        db: Database session.

    Returns:
        Theater: Newly created theater details.
    """

    new_theater = models.Theater(
        name=theater.name,
        location=theater.location,
        address=theater.address,
        phone=theater.phone
    )

    db.add(new_theater)
    db.commit()
    db.refresh(new_theater)

    return new_theater

# -----------------------------VIEW THEATERS-------------------------
@app.get(
    "/theaters/",
    response_model=list[schemas.TheaterResponse]
)
def get_all_theaters(db: Session = Depends(get_db)):
    """
    Retrieve all theaters from the database.

    Args:
        db: Database session.

    Returns:
        list: List of all theaters.
    """

    theaters = db.query(models.Theater).all()

    return theaters

# ------------------------VIEW SINGLE THEATER-------------------
@app.get(
    "/theaters/{theater_id}",
    response_model=schemas.TheaterResponse
)
def get_theater(
    theater_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieve a specific theater using its ID.

    Args:
        theater_id: Unique ID of the theater.
        db: Database session.

    Returns:
        Theater: Details of the requested theater.

    Raises:
        HTTPException: If the theater is not found.
    """

    theater = db.query(models.Theater).filter(
        models.Theater.id == theater_id
    ).first()

    if theater is None:
        raise HTTPException(
            status_code=404,
            detail="Theater not found"
        )

    return theater

# ====================SHOWS API===================

@app.post(
    "/shows/",
    response_model=schemas.ShowResponse,
    status_code=status.HTTP_201_CREATED
)
def create_show(
    show: schemas.ShowCreate,
    db: Session = Depends(get_db),
    _admin: models.User = Depends(require_admin),
):
    """
    Create a new movie show in a theater.

    Args:
        show: Show details received from the client.
        db: Database session.

    Returns:
        Show: Newly created show details.

    Raises:
        HTTPException: If the movie or theater does not exist.
    """

    # Check whether the movie exists
    movie = db.query(models.Movie).filter(
        models.Movie.id == show.movie_id
    ).first()

    if movie is None:
        raise HTTPException(
            status_code=404,
            detail="Movie not found"
        )

    # Check whether the theater exists
    theater = db.query(models.Theater).filter(
        models.Theater.id == show.theater_id
    ).first()

    if theater is None:
        raise HTTPException(
            status_code=404,
            detail="Theater not found"
        )

    # Create a new show
    new_show = models.Show(
        movie_id=show.movie_id,
        theater_id=show.theater_id,
        show_date=show.show_date,
        show_time=show.show_time,
        ticket_price=show.ticket_price
    )

    db.add(new_show)
    db.commit()
    db.refresh(new_show)

    return new_show

# ============================ Shows API====================
# --------------------------View All Shows API-------------------

# @app.get(
#     "/shows/",
#     response_model=list[schemas.ShowResponse]
# )
# def get_all_shows(db: Session = Depends(get_db)):
#     """
#     Retrieve all scheduled movie shows.

#     Args:
#         db: Database session.

#     Returns:
#         list: List of all scheduled shows.
#     """

#     shows = db.query(models.Show).all()

#     return shows



import os

@app.get(
    "/shows/",
    response_model=list[schemas.ShowResponse]
)
def get_all_shows(db: Session = Depends(get_db)):

    print("DATABASE FILE:", os.path.abspath("ticket_booking.db"))

    shows = db.query(models.Show).all()

    print("SHOW COUNT:", len(shows))

    return shows

# ----------------------------View Single Show API-----------------------

@app.get(
    "/shows/{show_id}",
    response_model=schemas.ShowResponse
)
def get_show(
    show_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieve a specific movie show using its ID.

    Args:
        show_id: Unique ID of the show.
        db: Database session.

    Returns:
        Show: Details of the requested show.

    Raises:
        HTTPException: If the show is not found.
    """

    show = db.query(models.Show).filter(
        models.Show.id == show_id
    ).first()

    if show is None:
        raise HTTPException(
            status_code=404,
            detail="Show not found"
        )

    return show
# ======================SHOW BOOKING CANCELING==============
# -------------------Adding of seats-----------------------
@app.post(
    "/seats/",
    response_model=schemas.ShowSeatResponse,
    status_code=status.HTTP_201_CREATED
)
def create_seat(
    seat: schemas.ShowSeatCreate,
    db: Session = Depends(get_db),
    _admin: models.User = Depends(require_admin),
):
    """
    Create a seat for a particular movie show.

    Args:
        seat: Seat details received from the client.
        db: Database session.

    Returns:
        ShowSeat: Newly created seat details.

    Raises:
        HTTPException: If the show does not exist
                       or the seat already exists.
    """

    # Check whether the show exists
    show = db.query(models.Show).filter(
        models.Show.id == seat.show_id
    ).first()

    if show is None:
        raise HTTPException(
            status_code=404,
            detail="Show not found"
        )

    # Check whether the seat already exists for this show
    existing_seat = db.query(models.ShowSeat).filter(
        models.ShowSeat.show_id == seat.show_id,
        models.ShowSeat.seat_number == seat.seat_number
    ).first()

    if existing_seat:
        raise HTTPException(
            status_code=400,
            detail="Seat already exists for this show"
        )

    # Create a new seat
    new_seat = models.ShowSeat(
        show_id=seat.show_id,
        seat_number=seat.seat_number
    )

    db.add(new_seat)
    db.commit()
    db.refresh(new_seat)

    return new_seat
# ------------------------View All Seats API---------------------

@app.get(
    "/seats/",
    response_model=list[schemas.ShowSeatResponse]
)
def get_all_seats(db: Session = Depends(get_db)):
    """
    Retrieve all seats from the database.

    Args:
        db: Database session.

    Returns:
        list: List of all seats.
    """

    seats = db.query(models.ShowSeat).all()

    return seats

# -------------------------View Seats of a Particular Show-----------------

@app.get(
    "/shows/{show_id}/seats",
    response_model=list[schemas.ShowSeatResponse]
)
def get_show_seats(
    show_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieve all seats belonging to a particular show.

    Args:
        show_id: Unique ID of the movie show.
        db: Database session.

    Returns:
        list: List of seats for the requested show.

    Raises:
        HTTPException: If the show does not exist.
    """

    show = db.query(models.Show).filter(
        models.Show.id == show_id
    ).first()

    if show is None:
        raise HTTPException(
            status_code=404,
            detail="Show not found"
        )

    seats = db.query(models.ShowSeat).filter(
        models.ShowSeat.show_id == show_id
    ).all()

    return seats
# --------------------------View Available Seats API------------------

@app.get(
    "/shows/{show_id}/available-seats",
    response_model=list[schemas.ShowSeatResponse]
)
def get_available_seats(
    show_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieve all available seats for a particular show.

    Args:
        show_id: Unique ID of the movie show.
        db: Database session.

    Returns:
        list: List of available seats.
    """

    show = db.query(models.Show).filter(
        models.Show.id == show_id
    ).first()

    if show is None:
        raise HTTPException(
            status_code=404,
            detail="Show not found"
        )

    seats = db.query(models.ShowSeat).filter(
        models.ShowSeat.show_id == show_id,
        models.ShowSeat.status == "AVAILABLE"
    ).all()

    return seats
# =======================seat booking==============
@app.post(
    "/bookings/",
    response_model=schemas.BookingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_booking(
    booking: schemas.BookingCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """
    Create a ticket booking for a selected movie show.

    Args:
        booking: Customer booking details.
        db: Database session.

    Returns:
        Booking: Newly created booking details.

    Raises:
        HTTPException: If the show or selected seats are invalid.
    """

    # Step 1: Check whether the show exists
    show = db.query(models.Show).filter(
        models.Show.id == booking.show_id
    ).first()

    if show is None:
        raise HTTPException(
            status_code=404,
            detail="Show not found"
        )

    # Step 2: Check duplicate seat IDs
    if len(booking.seat_ids) != len(set(booking.seat_ids)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate seat IDs are not allowed"
        )

    # Step 3: Retrieve selected seats
    seats = db.query(models.ShowSeat).filter(
        models.ShowSeat.id.in_(booking.seat_ids),
        models.ShowSeat.show_id == booking.show_id
    ).all()

    if len(seats) != len(booking.seat_ids):
        raise HTTPException(
            status_code=400,
            detail="One or more selected seats are invalid"
        )

    # Step 4: Check seat availability
    for seat in seats:
        if seat.status != "AVAILABLE":
            raise HTTPException(
                status_code=400,
                detail=f"Seat {seat.seat_number} is not available"
            )

    # Step 5: Calculate total amount
    total_amount = len(seats) * show.ticket_price

    # Step 6: Create booking
    new_booking = models.Booking(
        show_id=booking.show_id,
        user_id=user.id,
        customer_name=booking.customer_name,
        email=booking.email,
        total_amount=total_amount,
        status="RESERVED"
    )

    db.add(new_booking)
    db.flush()

    # Step 7: Connect selected seats with the booking
    for seat in seats:

        booking_seat = models.BookingSeat(
            booking_id=new_booking.id,
            seat_id=seat.id
        )

        db.add(booking_seat)

        # Mark the seat as booked
        seat.status = "BOOKED"

    # Step 8: Save all changes
    db.commit()
    db.refresh(new_booking)

    return new_booking
# --------------------------view all booking api----------------
@app.get(
    "/bookings/",
    response_model=list[schemas.BookingResponse]
)
def get_all_bookings(
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """
    Retrieve all customer bookings.

    Args:
        db: Database session.

    Returns:
        list: List of all bookings.
    """

    query = db.query(models.Booking)
    if user.role != "ADMIN":
        query = query.filter(models.Booking.user_id == user.id)
    bookings = query.all()

    return bookings

# ----------------------view single booking API-------------------
@app.get(
    "/bookings/{booking_id}",
    response_model=schemas.BookingResponse
)
def get_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """
    Retrieve a specific booking using its ID.

    Args:
        booking_id: Unique ID of the booking.
        db: Database session.

    Returns:
        Booking: Details of the requested booking.

    Raises:
        HTTPException: If the booking is not found.
    """

    booking = db.query(models.Booking).filter(
        models.Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if user.role != "ADMIN" and booking.user_id != user.id:
        raise HTTPException(status_code=403, detail="You cannot view this booking")

    return booking

# =============================CANCEL API=====================
# ---------------------CANCEL API----------------------------
@app.put("/bookings/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """
    Cancel a movie ticket booking and release its seats.

    Args:
        booking_id: Unique ID of the booking.
        db: Database session.

    Returns:
        dict: Cancellation confirmation message.

    Raises:
        HTTPException: If the booking does not exist
                       or is already cancelled.
    """

    # Step 1: Find the booking
    booking = db.query(models.Booking).filter(
        models.Booking.id == booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if user.role != "ADMIN" and booking.user_id != user.id:
        raise HTTPException(status_code=403, detail="You cannot cancel this booking")

    # Step 2: Check booking status
    if booking.status == "CANCELLED":
        raise HTTPException(
            status_code=400,
            detail="Booking is already cancelled"
        )

    # Step 3: Find seats associated with this booking
    booking_seats = db.query(models.BookingSeat).filter(
        models.BookingSeat.booking_id == booking_id
    ).all()

    # Step 4: Release the seats
    for booking_seat in booking_seats:

        seat = db.query(models.ShowSeat).filter(
            models.ShowSeat.id == booking_seat.seat_id
        ).first()

        if seat:
            seat.status = "AVAILABLE"

    # Step 5: Update booking status
    booking.status = "CANCELLED"

    # Step 6: Save changes
    db.commit()

    return {
        "message": "Booking cancelled successfully",
        "booking_id": booking_id,
        "status": booking.status
    }

# =========================PAYMENT========================
import uuid

@app.post(
    "/payments/",
    response_model=schemas.PaymentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_payment(
    payment: schemas.PaymentCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """
    Create a pending payment for an existing booking.

    Args:
        payment: Booking ID received from the client.
        db: Database session.

    Returns:
        Payment: Newly created pending payment.
    """

    booking = db.query(models.Booking).filter(
        models.Booking.id == payment.booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    if user.role != "ADMIN" and booking.user_id != user.id:
        raise HTTPException(status_code=403, detail="You cannot pay for this booking")

    if booking.status == "CANCELLED":
        raise HTTPException(
            status_code=400,
            detail="Cannot pay for a cancelled booking"
        )

    if booking.status == "CONFIRMED":
        raise HTTPException(
            status_code=400,
            detail="Booking is already confirmed"
        )

    new_payment = models.Payment(
        booking_id=booking.id,
        amount=booking.total_amount,
        status="PENDING",
        transaction_id="TXN-" + uuid.uuid4().hex[:12].upper()
    )

    db.add(new_payment)
    db.commit()
    db.refresh(new_payment)

    return new_payment
# --------------------view all payments-----------------
@app.get(
    "/payments/",
    response_model=list[schemas.PaymentResponse]
)
def get_all_payments(
    db: Session = Depends(get_db),
    _admin: models.User = Depends(require_admin),
):
    """
    Retrieve all payment records from the database.

    Args:
        db: Database session.

    Returns:
        list: List of all payment records.
    """

    payments = db.query(models.Payment).all()

    return payments
# -------------------------view single payment-----------------------
@app.get(
    "/payments/{payment_id}",
    response_model=schemas.PaymentResponse
)
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    _admin: models.User = Depends(require_admin),
):
    """
    Retrieve a specific payment using its ID.

    Args:
        payment_id: Unique ID of the payment.
        db: Database session.

    Returns:
        Payment: Details of the requested payment.

    Raises:
        HTTPException: If the payment is not found.
    """

    payment = db.query(models.Payment).filter(
        models.Payment.id == payment_id
    ).first()

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found"
        )

    return payment

# --------------------------webhook integration--------------------
@app.post("/payments/webhook/")
def payment_webhook(
    webhook: schemas.PaymentWebhook,
    db: Session = Depends(get_db)
):
    """
    Receive payment gateway notifications and update payment details.

    Args:
        webhook: Transaction ID and payment status.
        db: Database session.

    Returns:
        dict: Payment processing result.

    Raises:
        HTTPException: If the transaction or payment status is invalid.
    """

    # Step 1: Validate payment status
    if webhook.payment_status not in ["SUCCESS", "FAILED"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment status"
        )

    # Step 2: Find payment using transaction ID
    payment = db.query(models.Payment).filter(
        models.Payment.transaction_id == webhook.transaction_id
    ).first()

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment transaction not found"
        )

    # Step 3: Check whether payment is already processed
    if payment.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail="Payment has already been processed"
        )

    # Step 4: Find associated booking
    booking = db.query(models.Booking).filter(
        models.Booking.id == payment.booking_id
    ).first()

    if booking is None:
        raise HTTPException(
            status_code=404,
            detail="Booking not found"
        )

    # Step 5: Update payment status
    payment.status = webhook.payment_status

    # Step 6: Update booking status
    if webhook.payment_status == "SUCCESS":
        if booking.status == "RESERVED":
            booking.status = "CONFIRMED"
        else:
            raise HTTPException(
                status_code=400,
                detail="Booking is not available for confirmation"
            )

    elif webhook.payment_status == "FAILED":
        if booking.status != "RESERVED":
            raise HTTPException(
                status_code=400,
                detail="Booking is not available for payment processing"
            )

    # Step 7: Save changes
    db.commit()

    return {
        "message": "Payment webhook processed successfully",
        "transaction_id": payment.transaction_id,
        "payment_status": payment.status,
        "booking_status": booking.status
    }