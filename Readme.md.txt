# Document Management API

A **FastAPI-based backend service** for managing users and documents with role-based access control.

This system allows users to:

- Register and authenticate
- Upload documents
- Store document metadata
- Store full document files as **Base64 in PostgreSQL**
- Assign roles to users

The project is built using modern backend technologies and follows a clean modular architecture.

---

# Tech Stack

- **FastAPI** – API framework  
- **PostgreSQL** – relational database  
- **SQLAlchemy** – ORM for database interaction  
- **Alembic** – database migrations  
- **JWT Authentication** – secure login system  
- **Passlib (bcrypt)** – password hashing  
- **Pydantic** – data validation  

---

# Project Structure

```
app/
│
├── main.py                 # FastAPI application entry point
├── database.py             # Database configuration
├── models.py               # SQLAlchemy database models
├── schemas.py              # Pydantic schemas
│
├── routes/
│   ├── auth.py             # Authentication endpoints
│   ├── documents.py        # Document endpoints
│   └── users.py            # User endpoints
│
├── dependencies.py         # Shared dependencies
└── utils.py                # Utility functions

alembic/
│
├── versions/               # Migration versions
├── env.py
└── script.py.mako

requirements.txt
README.md
```

---

# Database Models

## User

Represents application users.

| Field | Type | Description |
|------|------|-------------|
| id | UUID | Primary key |
| name | string | User name |
| email | string | Unique email |
| hashed_password | string | Encrypted password |
| created_at | datetime | Account creation time |

Relationships:

- A user can have **multiple roles**
- A user can **upload multiple documents**

---

## Role

Defines system roles.

Example roles:

- Admin
- User
- Reviewer

| Field | Type |
|------|------|
| id | UUID |
| name | string |
| description | string |

---

## UserInRoles

Join table for the **many-to-many relationship** between users and roles.

| Field | Type |
|------|------|
| user_id | FK → users.id |
| role_id | FK → roles.id |

---

## Document

Stores document metadata.

| Field | Type | Description |
|------|------|-------------|
| id | integer | Primary key |
| title | string | Document title |
| author | string | Author name |
| page_count | integer | Number of pages |
| excerpt | text | Short preview |
| uploaded_at | datetime | Upload time |
| uploaded_by_id | FK | User who uploaded |

Each document is linked to **one metadata record containing the file**.

---

## DocumentMeta

Stores the full document file encoded as **Base64**.

| Field | Type |
|------|------|
| document_id | FK → documents.id |
| base64_content | text |

Separating metadata and content improves **database performance and query speed**.

---

# Database Configuration

Database connection is configured in **database.py**.

Example connection string:

```
DATABASE_URL = "postgresql://postgres:P%40ssw0rdx@localhost:5432/documents_db"
```

---

# Alembic Migrations

Alembic is used to manage **database schema migrations**.

### Initialize Alembic

```
alembic init alembic
```

### Configure Database

Edit `alembic.ini`

```
sqlalchemy.url = postgresql://postgres:P%40ssw0rdx@localhost:5432/documents_db
```

### Create Migration

Whenever models change:

```
alembic revision --autogenerate -m "create tables"
```

### Apply Migration

```
alembic upgrade head
```

---

# Running the Application

Start the FastAPI server:

```
uvicorn app.main:app --reload
```

Server runs at:

```
http://127.0.0.1:8000
```

---

# API Documentation

FastAPI automatically generates interactive documentation.

Swagger UI:

```
http://127.0.0.1:8000/docs
```

Alternative documentation:

```
http://127.0.0.1:8000/redoc
```

---

# Authentication

Authentication is implemented using **JWT tokens**.

Login flow:

1. User sends email and password  
2. Server validates credentials  
3. Server generates JWT token  
4. Client sends token in the Authorization header  

Example header:

```
Authorization: Bearer <jwt_token>
```

---

# Example Document Upload Payload

```json
{
  "title": "Machine Learning Paper",
  "author": "John Smith",
  "page_count": 25,
  "excerpt": "This paper explains neural networks...",
  "base64_content": "JVBERi0xLjQKJ..."
}
```

---

# Key Features

- User authentication  
- Role-based access control  
- Document upload and storage  
- Base64 document storage in PostgreSQL  
- SQLAlchemy ORM integration  
- Alembic database migrations  
- Automatic API documentation  

---

# Requirements

Example `requirements.txt`

```
fastapi
uvicorn
sqlalchemy
psycopg2-binary
alembic
python-jose
passlib[bcrypt]
pydantic
```

---

# Development Notes

- UUIDs are used for **users and roles**
- Documents use **auto-increment IDs**
- Documents are stored **directly inside the database**
- Alembic ensures **database schema consistency**