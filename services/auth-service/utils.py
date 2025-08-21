
from datetime import datetime, timedelta
from typing import Optional
import os
from jose import jwt, JWTError
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

JWT_SECRET = os.getenv("JWT_SECRET", "change-me")
ALGO = "HS256"

bearer = HTTPBearer(auto_error=False)

def create_access_token(sub: str, role: str, expires_minutes: int = 60*24) -> str:
    payload = {"sub": sub, "role": role, "exp": datetime.utcnow() + timedelta(minutes=expires_minutes), "iat": datetime.utcnow()}
    return jwt.encode(payload, JWT_SECRET, algorithm=ALGO)

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGO])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return {"sub": payload.get("sub"), "role": payload.get("role")}
