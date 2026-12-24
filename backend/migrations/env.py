from alembic import context
from sqlmodel import SQLModel

from app import models  # Register the tables with SQLModel metadata.
from app.database import engine


if context.is_offline_mode():
    context.configure(
        url=engine.url, target_metadata=SQLModel.metadata, literal_binds=True, render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=SQLModel.metadata, render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()
