import uuid
from datetime import datetime
from sqlalchemy import String,DateTime,ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base

class Document(Base):
    __tablename__ = 'documents'
    
    id: Mapped[int] = mapped_column(primary_key=True)
    original_filename: Mapped[str] = mapped_column(String(255),nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255),nullable=False)
    owner_id: Mapped[int] = mapped_column(ForeignKey('users.id'),nullable=False)
    owner: Mapped['User'] = relationship(back_populates='documents')
    created_at: Mapped[datetime] = mapped_column(DateTime,default=datetime.utcnow)
    


class User(Base):
    __tablename__ = 'users'
    
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    documents: Mapped[list['Document']] = relationship(back_populates='owner')
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )