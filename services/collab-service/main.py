
from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, DateTime, Enum as SAEnum
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from datetime import datetime
import os, enum
from utils import get_current_user

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./collab.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class CollabStatus(str, enum.Enum):
    PENDING="PENDING"; ACCEPTED="ACCEPTED"; REJECTED="REJECTED"

class Collaboration(Base):
    __tablename__ = "collaborations"
    id = Column(Integer, primary_key=True)
    requester_ngo_id = Column(Integer, nullable=False)
    receiver_ngo_id = Column(Integer, nullable=False)
    status = Column(SAEnum(CollabStatus), nullable=False, default=CollabStatus.PENDING)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)

app = FastAPI(title="Collaboration Service", version="0.2.0")

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class CollabIn(BaseModel):
    receiver_ngo_id: int

@app.get("/")
def list_collabs(db: Session = Depends(get_db), user=Depends(get_current_user)):
    items = db.query(Collaboration).all()
    return [dict(id=c.id, requester_ngo_id=c.requester_ngo_id, receiver_ngo_id=c.receiver_ngo_id, status=c.status.value) for c in items]

@app.post("/", status_code=201)
def create_collab(data: CollabIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user["role"] != "NGO":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only NGO can request collaboration")
    requester_ngo_id = int(user["sub"])
    collab = Collaboration(requester_ngo_id=requester_ngo_id, receiver_ngo_id=data.receiver_ngo_id, status=CollabStatus.PENDING)
    db.add(collab); db.commit(); db.refresh(collab)
    return {"id": collab.id, "status": collab.status.value}

@app.post("/{collab_id}/respond")
def respond(collab_id: int, action: str, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user["role"] != "NGO":
        raise HTTPException(status_code=403, detail="Only NGO can respond")
    collab = db.query(Collaboration).get(collab_id)
    if not collab: raise HTTPException(status_code=404, detail="Not found")
    if action == "accept": collab.status = CollabStatus.ACCEPTED
    elif action == "reject": collab.status = CollabStatus.REJECTED
    else: raise HTTPException(status_code=400, detail="action must be accept|reject")
    db.commit()
    return {"id": collab.id, "status": collab.status.value}
