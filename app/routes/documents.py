from fastapi import APIRouter, UploadFile, File, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from passlib.context import CryptContext
from typing import List
from pydantic import BaseModel, EmailStr

from ..database import SessionLocal
from ..models import Document, User, Role, UserInRoles, DocumentMeta
from ..schemas import DocumentResponse, DocumentUpdateSchema
from ..services.pdf_service import extract_metadata
from ..services.auth_service import (
    create_access_token,
    get_current_user,
    require_roles
)
import base64
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import StreamingResponse
from io import BytesIO
from sqlalchemy.orm import joinedload
from typing import Optional
router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")



# DATABASE DEPENDENCY

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



# LOGIN ENDPOINT

@router.post("/auth/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):

    user = db.query(User).filter(User.email == form_data.username).first()

    if not user or not pwd_context.verify(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    roles = [ur.role.name for ur in user.roles]

    token = create_access_token(user.id, roles)

    return {"access_token": token, "token_type": "bearer"}



# DOCUMENT ENDPOINTS

@router.post("/documents", response_model=DocumentResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "editor"))
):
    # Extract metadata first
    metadata = extract_metadata(file)

    # Reset file pointer (extract_metadata probably read the file already)
    file.file.seek(0)
    pdf_bytes = await file.read()

    # Convert to base64
    base64_content = base64.b64encode(pdf_bytes).decode("utf-8")

    # Check for duplicate (same as before)
    title = metadata.get("title")
    author = metadata.get("author")
    existing_doc = db.query(Document).filter(
        Document.title == title,
        Document.author == author
    ).first()

    if existing_doc:
        raise HTTPException(
            status_code=400,
            detail=f"A document with title '{title}' by '{author}' already exists."
        )

    # Create document + meta in ONE transaction
    document = Document(**metadata, uploaded_by_id=current_user.id)
    db.add(document)
    db.flush()                    # generates document.id without committing yet

    document_meta = DocumentMeta(
        document_id=document.id,
        base64_content=base64_content
    )
    db.add(document_meta)

    db.commit()
    db.refresh(document)

    return document

@router.get("/documents/{id}/download")
def download_document(
    id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "editor", "viewer"))
):
    # Get both document (for filename) and meta in one query
    result = db.query(Document, DocumentMeta).join(DocumentMeta).filter(
        Document.id == id
    ).first()

    if not result:
        raise HTTPException(status_code=404, detail="Document or content not found")

    doc, meta = result

    # Decode base64 back to binary PDF
    pdf_bytes = base64.b64decode(meta.base64_content)

    # Return as downloadable file
    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{doc.title.replace(" ", "_")}.pdf"'
        }
    )


@router.get("/documents", response_model=List[DocumentResponse])
def get_documents(
    title: str | None = Query(None),
    author: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "editor", "viewer"))
):

    query = db.query(Document)

    if title or author:
        query = query.filter(
            or_(
                Document.title.ilike(f"%{title}%") if title else False,
                Document.author.ilike(f"%{author}%") if author else False
            )
        )

    return query.all()


@router.get("/documents/{id}", response_model=DocumentResponse)
def get_document(id: str, db: Session = Depends(get_db), current_user=Depends(require_roles("admin", "editor", "viewer"))):

    doc = db.query(Document).filter(Document.id == id).first()

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    return doc


@router.delete("/documents/{id}")
def delete_document(
    id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):

    doc = db.query(Document).filter(Document.id == id).first()

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    db.delete(doc)
    db.commit()

    return {"detail": f"Document '{doc.title}' deleted."}



# USER & ROLE SCHEMAS

class CreateRoleSchema(BaseModel):
    name: str
    description: str | None = None


class CreateUserSchema(BaseModel):
    name: str
    email: EmailStr
    password: str


class AssignRoleSchema(BaseModel):
    role_id: str



# ROLE ENDPOINTS

@router.post("/roles")
def create_role(role: CreateRoleSchema, db: Session = Depends(get_db), current_user=Depends(require_roles("admin"))):

    existing_role = db.query(Role).filter(Role.name == role.name).first()

    if existing_role:
        raise HTTPException(status_code=400, detail="Role already exists")

    new_role = Role(name=role.name, description=role.description)

    db.add(new_role)
    db.commit()
    db.refresh(new_role)

    return new_role


@router.get("/roles")
def get_roles(db: Session = Depends(get_db), current_user=Depends(require_roles("admin"))):
    return db.query(Role).all()



# USER ENDPOINTS

@router.post("/users")
def create_user(user: CreateUserSchema, db: Session = Depends(get_db), current_user=Depends(require_roles("admin"))):

    existing_user = db.query(User).filter(User.email == user.email).first()

    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")

    hashed_password = pwd_context.hash(user.password[:72])

    new_user = User(
        name=user.name,
        email=user.email,
        hashed_password=hashed_password
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.get("/users")
def get_users(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin"))
):
    # Use joinedload to eagerly load roles
    users = db.query(User).options(joinedload(User.roles).joinedload(UserInRoles.role)).all()
    
    # Return serialized data with roles
    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "roles": [{"id": ur.role.id, "name": ur.role.name} for ur in u.roles]
        }
        for u in users
    ]



# ASSIGN ROLE TO USER

@router.post("/users/{user_id}/roles")
def assign_role(user_id: str, payload: AssignRoleSchema, db: Session = Depends(get_db), current_user=Depends(require_roles("admin"))):

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role = db.query(Role).filter(Role.id == payload.role_id).first()

    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    existing = db.query(UserInRoles).filter(
        UserInRoles.user_id == user.id,
        UserInRoles.role_id == role.id
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="User already has this role")

    user_role = UserInRoles(user_id=user.id, role_id=role.id)

    db.add(user_role)
    db.commit()

    return {"detail": f"Role '{role.name}' assigned to user '{user.name}'"}

@router.patch("/documents/{id}", response_model=DocumentResponse)
def edit_document_metadata(
    id: int,
    update: DocumentUpdateSchema,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "editor"))
):
    # Fetch the document
    doc = db.query(Document).filter(Document.id == id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Update only fields that are provided
    if update.title is not None:
        doc.title = update.title
    if update.author is not None:
        doc.author = update.author
    if update.page_count is not None:
        doc.page_count = update.page_count
    if update.excerpt is not None:
        doc.excerpt = update.excerpt

    db.commit()
    db.refresh(doc)

    return doc