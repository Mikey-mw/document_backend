from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models import Document
from ..schemas import DocumentResponse
from ..services.pdf_service import extract_metadata

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/upload", response_model=DocumentResponse)
async def upload_pdf(file: UploadFile = File(...), db: Session = Depends(get_db)):

    metadata = extract_metadata(file)

    document = Document(**metadata)

    db.add(document)
    db.commit()
    db.refresh(document)

    return document


@router.get("/documents", response_model=list[DocumentResponse])
def get_documents(db: Session = Depends(get_db)):

    return db.query(Document).all()


@router.get("/documents/{id}", response_model=DocumentResponse)
def get_document(id: int, db: Session = Depends(get_db)):

    return db.query(Document).filter(Document.id == id).first()