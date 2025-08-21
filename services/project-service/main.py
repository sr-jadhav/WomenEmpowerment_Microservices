
from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Enum as SAEnum
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from datetime import datetime
import enum, os
from utils import get_current_user

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./project.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class ProjectStatus(str, enum.Enum):
    DRAFT="DRAFT"; ACTIVE="ACTIVE"; COMPLETED="COMPLETED"; ARCHIVED="ARCHIVED"

class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    location = Column(String(255), nullable=True)
    status = Column(SAEnum(ProjectStatus), nullable=False, default=ProjectStatus.ACTIVE)
    ngo_id = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(engine)

app = FastAPI(title="Project Service", version="0.2.0")

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

class ProjectIn(BaseModel):
    title: str; description: str; location: str | None = None; status: ProjectStatus = ProjectStatus.ACTIVE; ngo_id: int

@app.get("/")
def list_projects(db: Session = Depends(get_db)):
    items = db.query(Project).order_by(Project.created_at.desc()).all()
    return [dict(id=p.id, title=p.title, description=p.description, location=p.location, status=p.status.value, ngo_id=p.ngo_id) for p in items]

@app.post("/", status_code=201)
def create_project(data: ProjectIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if user["role"] != "NGO":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only NGO can create projects")
    obj = Project(title=data.title, description=data.description, location=data.location, status=data.status, ngo_id=data.ngo_id)
    db.add(obj); db.commit(); db.refresh(obj)
    return {"id": obj.id, "title": obj.title}

@app.get("/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):
    obj = db.query(Project).get(project_id)
    if not obj: raise HTTPException(status_code=404, detail="Not found")
    return dict(id=obj.id, title=obj.title, description=obj.description, location=obj.location, status=obj.status.value, ngo_id=obj.ngo_id)
