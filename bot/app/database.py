"""Подключение к БД. Миграции — на бэкенде."""
from urllib.parse import urlparse, urlunparse, parse_qs

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)
from app.config import DATABASE_URL


def build_async_url_and_args(raw_url: str) -> tuple[str, dict]:
    """
    Преобразует DATABASE_URL из libpq-формата (Neon, Render, Supabase)
    в то, что понимает SQLAlchemy + asyncpg native.

    - Приводит схему к postgresql+asyncpg://
    - Вырезает libpq-параметры (sslmode, channel_binding, options...)
    - Переносит требование SSL в connect_args (asyncpg понимает ssl)
    - Учитывает pgbouncer-pooler Neon (statement_cache_size = 0)
    """
    # 1) Схема: postgres:// и postgresql:// → postgresql+asyncpg://
    if raw_url.startswith("postgres://"):
        raw_url = "postgresql://" + raw_url[len("postgres://"):]
    if raw_url.startswith("postgresql://"):
        raw_url = "postgresql+asyncpg://" + raw_url[len("postgresql://"):]

    parsed = urlparse(raw_url)
    query = parse_qs(parsed.query)

    # 2) Отрезаем всю query-строку — в asyncpg она не нужна
    clean_url = urlunparse(parsed._replace(query=""))

    # 3) SSL: смотрим sslmode и конвертируем в asyncpg-параметр
    sslmode = (query.get("sslmode") or ["prefer"])[0].lower()
    ssl_setting: bool = sslmode in ("require", "verify-ca", "verify-full", "prefer")

    connect_args: dict = {"ssl": ssl_setting}

    # 4) Neon pooler (pgbouncer) не поддерживает prepared statements
    if parsed.hostname and "pooler" in parsed.hostname:
        connect_args["statement_cache_size"] = 0

    return clean_url, connect_args


db_url, connect_args = build_async_url_and_args(DATABASE_URL)

engine = create_async_engine(
    db_url,
    echo=False,
    pool_pre_ping=True,
    pool_size=3,
    max_overflow=2,
    connect_args=connect_args,
)

async_session = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)
