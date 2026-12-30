"""
Database configuration module for the Online Movie Ticket Booking System.
This module configures the SQLite database connection
and provides database sessions for the application.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Database URL
DATABASE_URL = "sqlite:///./ticket_booking.db"

# Create database engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create database session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base class for database models
Base = declarative_base()


def get_db():
    """
    Provide a database session for API requests.

    Yields:
        Session: An active SQLAlchemy database session.

    The session is automatically closed after use.
    """
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
