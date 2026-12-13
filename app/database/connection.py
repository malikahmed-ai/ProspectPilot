
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if not DATABASE_URL:
    if APP_ENV == "production":
        raise RuntimeError(
            "DATABASE_URL must be configured in production."
        )

    DATABASE_URL = "sqlite:///./prospectpilot.db"

if APP_ENV == "production" and DATABASE_URL.startswith("sqlite"):
    raise RuntimeError(
        "SQLite is not allowed in production."
    )

database_url = make_url(DATABASE_URL)

engine_options = {
    "pool_pre_ping": True,
    "echo": False,
}

connect_args = {}

if database_url.drivername.startswith("sqlite"):
    connect_args["check_same_thread"] = False
    engine_options["connect_args"] = connect_args

else:
    engine_options.update({
        "pool_size": 5,
        "max_overflow": 5,
        "pool_timeout": 30,
        "pool_recycle": 300,
    })

    if APP_ENV == "production":
        query = dict(database_url.query)
        query["sslmode"] = "require"
        database_url = database_url.set(query=query)

    engine_options["connect_args"] = {
        "connect_timeout": 10,
    }

engine = create_engine(
    database_url,
    **engine_options,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()

    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
