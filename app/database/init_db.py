
from app.database.connection import Base, engine

# Import models so SQLAlchemy registers their tables.
from app.database.models import ResearchReport


def initialize_database():
    """Create database tables that do not already exist."""

    Base.metadata.create_all(bind=engine)

    print("ProspectPilot database initialized successfully.")
    print("Registered tables:", list(Base.metadata.tables.keys()))


if __name__ == "__main__":
    initialize_database()
