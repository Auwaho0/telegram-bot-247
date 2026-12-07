"""Подключение к БД (миграции — на бэкенде)."""
import ssl
from sqlalchemy.ext.asyncio import (
    create_async_engine, async_sessionmaker, AsyncSession
)
from app.config import DATABASE_URL


# Убираем sslmode из URL, если он там есть (Render, Fly.io и др. добавляют его автоматически)
db_url = DATABASE_URL.replace("?sslmode=require", "").replace("&sslmode=require", "")

engine = create_async_engine(
    db_url,
    echo=False,
    pool_pre_ping=True,
    pool_size=3,
    max_overflow=2,
    connect_args={"ssl": True},  # asyncpg-совместимый способ требовать SSL
)

async_session = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)
