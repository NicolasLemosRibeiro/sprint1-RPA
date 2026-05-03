"""Conexao com o banco e bootstrap das tabelas."""

from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.config import settings
from src.logger import logger
from src.models import Base

# check_same_thread=False eh necessario porque o APScheduler usa threads
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.DATABASE_URL, echo=False, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db():
    logger.info("Inicializando banco em {}", settings.DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    logger.info("Schema criado/verificado.")


@contextmanager
def get_session():
    s = SessionLocal()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()
