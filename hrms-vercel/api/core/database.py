"""
Database session for Vercel serverless.

IMPORTANT: Vercel functions are stateless — a new instance may spin up for
every request. We use NullPool (no persistent connections) + Supabase's
built-in PgBouncer connection pooler (port 6543) to stay within Postgres
connection limits.

Set DATABASE_URL to the Supabase *Session* pooler URL:
  postgresql://postgres.[ref]:[password]@aws-0-[region].pooler.supabase.com:6543/postgres
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool
from api.core.config import settings


def _get_async_url() -> str:
    url = settings.DATABASE_URL
    # Ensure asyncpg driver
    url = url.replace("postgresql://", "postgresql+asyncpg://")
    url = url.replace("postgres://", "postgresql+asyncpg://")
    return url


# NullPool: don't keep connections open between requests (critical for serverless)
engine = create_async_engine(
    _get_async_url(),
    poolclass=NullPool,
    echo=False,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    """FastAPI dependency — yields a fresh DB session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
