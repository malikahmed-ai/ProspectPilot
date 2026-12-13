
from app.database.connection import Base, engine

# Import all models so SQLAlchemy registers their tables.
from app.database import models  # noqa: F401


def initialize_database():
    """
    Development-only database initialization.

    Production schema changes must be applied
    through Alembic migrations.
    """

    import os

    app_env = os.getenv(
        "APP_ENV",
        "development"
    ).strip().lower()

    if app_env == "production":
        raise RuntimeError(
            "Production database initialization "
            "must use Alembic migrations."
        )

    Base.metadata.create_all(bind=engine)

    print("Development database initialized.")
    print(
        "Registered tables:",
        list(Base.metadata.tables.keys())
    )


if __name__ == "__main__":
    initialize_database()
