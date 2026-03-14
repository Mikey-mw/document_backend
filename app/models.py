# app/models.py
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from .database import Base

# -------------------
# User / Role Models
# -------------------

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to user roles
    roles = relationship("UserInRoles", back_populates="user")
    uploaded_documents = relationship("Document", back_populates="uploaded_by")

class Role(Base):
    __tablename__ = "roles"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, unique=True, nullable=False)
    description = Column(String, nullable=True)

    users = relationship("UserInRoles", back_populates="role")

class UserInRoles(Base):
    __tablename__ = "user_in_roles"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    role_id = Column(String, ForeignKey("roles.id"), primary_key=True)

    user = relationship("User", back_populates="roles")
    role = relationship("Role", back_populates="users")


# -------------------
# Document Model
# -------------------

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    author = Column(String, nullable=False)
    page_count = Column(Integer, nullable=False)
    excerpt = Column(Text)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    uploaded_by_id = Column(String, ForeignKey("users.id"), nullable=True)
    uploaded_by = relationship("User", back_populates="uploaded_documents")
    meta = relationship("DocumentMeta", back_populates="document", uselist=False, cascade="all, delete, delete-orphan")
    
class DocumentMeta(Base):
    __tablename__ = "document_meta"

    document_id = Column(
        Integer,
        ForeignKey("documents.id", ondelete="CASCADE"),
        primary_key=True
    )
    base64_content = Column(Text, nullable=False)   # stores the full PDF in base64

    # Relationship back to Document
    document = relationship("Document", back_populates="meta")