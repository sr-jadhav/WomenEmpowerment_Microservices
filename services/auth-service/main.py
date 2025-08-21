
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Enum as SAEnum
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from datetime import datetime
from passlib.hash import bcrypt
import os, enum
from utils import create_access_token, get_current_user

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./auth.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class Role(str, enum.Enum):
    WOMAN="WOMAN"; NGO="NGO"; DONOR="DONOR"; VOLUNTEER="VOLUNTEER"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(SAEnum(Role), nullable=False, default=Role.WOMAN)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)

app = FastAPI(title="Auth Service", version="0.2.0")

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class RegisterIn(BaseModel):
    email: EmailStr; password: str; full_name: str; role: Role

class LoginIn(BaseModel):
    email: EmailStr; password: str

@app.post("/register", status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter_by(email=data.email.lower()).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(email=data.email.lower(), password_hash=bcrypt.hash(data.password), full_name=data.full_name, role=data.role)
    db.add(user); db.commit()
    return {"id": user.id, "email": user.email, "role": user.role.value}

@app.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=data.email.lower()).first()
    if not user or not bcrypt.verify(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(sub=str(user.id), role=user.role.value)
    return {"access_token": token, "token_type": "bearer"}

@app.get("/me")
def me(user=Depends(get_current_user)):
    return {"user_id": user["sub"], "role": user["role"]}
