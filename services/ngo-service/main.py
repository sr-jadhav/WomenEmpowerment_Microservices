
from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from datetime import datetime
import os
from utils import get_current_user

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ngo.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class NGO(Base):
    __tablename__ = "ngos"
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    website = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    owner_user_id = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)

app = FastAPI(title="NGO Service", version="0.2.0")

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class NGOIn(BaseModel):
    name: str; description: str | None = None; website: str | None = None
    phone: str | None = None; email: EmailStr | None = None

@app.get("/")
def list_ngos(db: Session = Depends(get_db)):
    items = db.query(NGO).order_by(NGO.created_at.desc()).all()
    return [{"id": n.id, "name": n.name, "description": n.description, "website": n.website, "phone": n.phone, "email": n.email, "owner_user_id": n.owner_user_id} for n in items]

@app.post("/", status_code=201)
def create_ngo(data: NGOIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user["role"] != "NGO":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only NGO role can create NGO")
    existing = db.query(NGO).filter_by(owner_user_id=int(user["sub"])).first()
    if existing: raise HTTPException(status_code=400, detail="You already own an NGO")
    obj = NGO(name=data.name, description=data.description, website=data.website, phone=data.phone, email=data.email, owner_user_id=int(user["sub"]))
    db.add(obj); db.commit(); db.refresh(obj)
    return {"id": obj.id, "name": obj.name}

@app.get("/{ngo_id}")
def get_ngo(ngo_id: int, db: Session = Depends(get_db)):
    obj = db.query(NGO).get(ngo_id)
    if not obj: raise HTTPException(status_code=404, detail="Not found")
    return {"id": obj.id, "name": obj.name, "description": obj.description, "website": obj.website, "phone": obj.phone, "email": obj.email, "owner_user_id": obj.owner_user_id}
