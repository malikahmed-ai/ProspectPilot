
from sqlalchemy import inspect, text

from app.database.connection import Base, engine
from app.database.models import User, ResearchReport


def migrate():
    # Create new tables, including users.
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    columns = [
        column["name"]
        for column in inspector.get_columns("research_reports")
    ]

    if "user_id" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE research_reports "
                    "ADD COLUMN user_id INTEGER "
                    "REFERENCES users(id)"
                )
            )

        print("Added user_id column.")

    inspector = inspect(engine)

    indexes = [
        index["name"]
        for index in inspector.get_indexes("research_reports")
    ]

    if "ix_research_reports_user_id" not in indexes:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE INDEX ix_research_reports_user_id "
                    "ON research_reports (user_id)"
                )
            )

    print("Migration completed successfully.")
    print("Existing research reports preserved.")
    print("Registered tables:", list(Base.metadata.tables.keys()))


if __name__ == "__main__":
    migrate()
