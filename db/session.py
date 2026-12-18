from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def create_db(
    database_url: str | URL,
) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=0,
        pool_timeout=10.0,
        connect_args={"timeout": 10.0, "command_timeout": 10.0},
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    return engine, session_factory
