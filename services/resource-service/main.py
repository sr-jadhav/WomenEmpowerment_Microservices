
from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from datetime import datetime
import os
from utils import get_current_user

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./resource.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class Resource(Base):
    __tablename__ = "resources"
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    link = Column(String(255), nullable=True)
    ngo_id = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)

app = FastAPI(title="Resource Service", version="0.2.0")

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class ResourceIn(BaseModel):
    title: str; type: str; description: str | None = None; link: str | None = None; ngo_id: int

@app.get("/")
def list_resources(db: Session = Depends(get_db)):
    items = db.query(Resource).order_by(Resource.created_at.desc()).all()
    return [dict(id=r.id, title=r.title, type=r.type, description=r.description, link=r.link, ngo_id=r.ngo_id) for r in items]

@app.post("/", status_code=201)
def create_resource(data: ResourceIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user["role"] != "NGO":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only NGO can create resources")
    obj = Resource(title=data.title, type=data.type, description=data.description, link=data.link, ngo_id=data.ngo_id)
    db.add(obj); db.commit(); db.refresh(obj)
    return {"id": obj.id, "title": obj.title}

@app.get("/{resource_id}")
def get_resource(resource_id: int, db: Session = Depends(get_db)):
    obj = db.query(Resource).get(resource_id)
    if not obj: raise HTTPException(status_code=404, detail="Not found")
    return dict(id=obj.id, title=obj.title, type=obj.type, description=obj.description, link=obj.link, ngo_id=obj.ngo_id)
