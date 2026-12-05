import os
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker

BASELINE_DIR = "baselines_store"
os.makedirs(BASELINE_DIR, exist_ok=True)

DATABASE_URL = "sqlite:///./visionguard.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class GoldenBaseline(Base):
    __tablename__ = "golden_baselines"
    __table_args__ = (
        UniqueConstraint("screen_name", "viewport", "branch", name="uq_screen_viewport_branch"),
    )

    id = Column(Integer, primary_key=True, index=True)
    screen_name = Column(String(150), nullable=False, index=True)
    viewport = Column(String(50), default="desktop", nullable=False)
    branch = Column(String(100), default="main", nullable=False)
    image_path = Column(String(255), nullable=False)
    default_ignore_regions = Column(Text, default="[]")  # Stored JSON list of BoundingBoxes
    approved_by = Column(String(100), default="ci-bot")
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()