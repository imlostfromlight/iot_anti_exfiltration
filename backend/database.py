from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = "sqlite:///./iot_safe.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from models import Device, SensorReading, NetworkEvent, Alert
    Base.metadata.create_all(bind=engine)
    _migrate()


def _migrate():
    """Add columns that didn't exist in earlier versions of the schema."""
    with engine.connect() as conn:
        existing = {r[1] for r in conn.exec_driver_sql("PRAGMA table_info(devices)")}
        if "is_quarantined" not in existing:
            conn.exec_driver_sql(
                "ALTER TABLE devices ADD COLUMN is_quarantined BOOLEAN DEFAULT 0"
            )
            conn.commit()
