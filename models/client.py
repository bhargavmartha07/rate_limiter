from sqlalchemy import Column, Integer, String, DateTime, func

from config.database import Base


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    client_id = Column(String(255), unique=True, nullable=False, index=True)
    api_key = Column(String(255), nullable=False)
    api_key_hash = Column(String(64), unique=True, nullable=False, index=True)
    max_requests = Column(Integer, nullable=False)
    window_seconds = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
