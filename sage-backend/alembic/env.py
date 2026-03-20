from sqlalchemy import engine_from_config, pool

from alembic import context
from core.containers import ApplicationContainer
from models import Base


# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Get the synchronous URL for Alembic
# Only set URL if running from command line (not programmatically)
# Note: This is a bootstrap context for Alembic migrations.
# We intentionally instantiate the container here because:
# 1. Alembic runs outside the FastAPI application lifecycle
# 2. We need database configuration before migrations can run
# 3. Wiring is not available in this context
# 4. This code runs once per migration command
if not config.get_main_option("sqlalchemy.url"):
    container = ApplicationContainer()
    database = container.database()
    config.set_main_option("sqlalchemy.url", database._get_alembic_url())

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


# Tables to ignore during autogenerate (managed by other systems)
def include_object(object, name, type_, reflected, compare_to):
    """
    Include object in autogenerate comparison.
    Return False to skip the object.
    """
    # Ignore LangGraph checkpoint tables
    if type_ == "table" and name in [
        "checkpoint_blobs",
        "checkpoint_migrations",
        "checkpoint_writes",
        "checkpoints",
    ]:
        return False
    return True


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    """Helper to run migrations with a given connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # Check if connection is provided via attributes (for programmatic usage)
    connectable = config.attributes.get("connection", None)

    if connectable is None:
        # Only create Engine if we don't have a Connection from the outside
        connectable = engine_from_config(
            config.get_section(config.config_ini_section, {}),
            prefix="sqlalchemy.",
            poolclass=pool.NullPool,
        )

        with connectable.connect() as connection:
            do_run_migrations(connection)
    else:
        # Use the provided connection (from programmatic call)
        # Connection is already in a transaction, don't start a new one
        do_run_migrations(connectable)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
