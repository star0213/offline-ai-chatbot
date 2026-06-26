"""数据库引擎与会话工厂"""

from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session

from app.config import settings
from app.database.models import Base


def create_engine_and_session_factory(database_url: str | None = None):
    """创建 SQLAlchemy 引擎和会话工厂

    支持 SQLite WAL 模式 + 外键约束
    """
    url = database_url or settings.database_url

    connect_args: dict = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_engine(
        url,
        echo=False,
        connect_args=connect_args,
        # SQLite 连接池设置
        pool_pre_ping=True,
    )

    # SQLite: 启用 WAL + 外键
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        if url.startswith("sqlite"):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # 确保 data 目录存在
    db_path = settings.db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # 创建所有表
    Base.metadata.create_all(bind=engine)

    return engine, SessionLocal
