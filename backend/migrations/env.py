from alembic import context

from app.config import database_engine
from app.models import Base

engine = database_engine()
with engine.begin() as connection:
    if engine.dialect.name == "postgresql":
        # Serialize migrations even when two application instances start together.
        connection.exec_driver_sql("SELECT pg_advisory_xact_lock(47031271)")
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
