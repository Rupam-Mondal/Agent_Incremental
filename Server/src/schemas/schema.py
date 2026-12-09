from sqlalchemy import String, JSON
from sqlalchemy.ext.mutable import MutableList
from sqlalchemy.orm import Mapped, mapped_column

from src.config.db_config import Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    chat: Mapped[list[str]] = mapped_column(MutableList.as_mutable(JSON), default=list)