from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User


async def insert_user(
    session: AsyncSession,
    *,
    telegram_id: int,
    first_name: str,
    last_name: str | None,
    username: str | None,
) -> None:
    statement = insert(User).values(
        telegram_id=telegram_id,
        first_name=first_name,
        last_name=last_name,
        username=username,
    )
    statement = statement.on_conflict_do_update(
        index_elements=[User.telegram_id],
        set_={
            "first_name": statement.excluded.first_name,
            "last_name": statement.excluded.last_name,
            "username": statement.excluded.username,
        },
    )
    await session.execute(statement)


async def get_user(
    session: AsyncSession,
    telegram_id: int,
) -> User | None:
    statement = select(User).where(User.telegram_id == telegram_id)
    return await session.scalar(statement)


async def update_user_about(
    session: AsyncSession,
    telegram_id: int,
    about: str | None,
) -> bool:
    statement = (
        update(User)
        .where(User.telegram_id == telegram_id)
        .values(about=about)
        .returning(User.telegram_id)
    )
    return (await session.scalar(statement)) is not None


async def delete_user(session: AsyncSession, telegram_id: int) -> bool:
    statement = (
        delete(User).where(User.telegram_id == telegram_id).returning(User.telegram_id)
    )
    return (await session.scalar(statement)) is not None
