from fastapi import FastAPI

from .database import engine, Base
from .routes import documents

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Document Metadata API")

app.include_router(documents.router)