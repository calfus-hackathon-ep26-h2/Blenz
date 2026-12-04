from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.core.config import Settings
from app.core.passwords import hash_password
from app.models.user import User


async def ensure_initial_admin(factory: async_sessionmaker[AsyncSession], settings: Settings) -> None:
    """Creates the first admin from INITIAL_ADMIN_* when the users table is empty."""
    if not (settings.initial_admin_email and settings.initial_admin_password):
        return
    async with factory() as session:
        if await session.scalar(select(User.id).limit(1)) is not None:
            return
        session.add(User(
            email=settings.initial_admin_email.strip().lower(),
            name="Administrator",
            role="admin",
            password_hash=hash_password(settings.initial_admin_password),
        ))
        await session.commit()
