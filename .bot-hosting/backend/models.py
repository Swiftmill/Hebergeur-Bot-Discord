import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base


class BotLanguage(str, enum.Enum):
    python = "python"
    node = "node"


class BotStatus(str, enum.Enum):
    running = "running"
    stopped = "stopped"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    bots = relationship("Bot", back_populates="owner", cascade="all, delete")


class Bot(Base):
    __tablename__ = "bots"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)
    language = Column(String, nullable=False)
    entrypoint = Column(String, nullable=False)
    working_dir = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="bots")
    process = relationship("BotProcess", back_populates="bot", uselist=False, cascade="all, delete")


class BotProcess(Base):
    __tablename__ = "bot_processes"

    id = Column(Integer, primary_key=True, index=True)
    bot_id = Column(Integer, ForeignKey("bots.id", ondelete="CASCADE"), nullable=False, unique=True)
    pid = Column(Integer, nullable=True)
    status = Column(String, default=BotStatus.stopped.value)
    last_started_at = Column(DateTime, nullable=True)
    last_stopped_at = Column(DateTime, nullable=True)
    log_file_path = Column(String, nullable=True)

    bot = relationship("Bot", back_populates="process")
