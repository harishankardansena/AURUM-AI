import os
from pathlib import Path
import subprocess
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from app.config import settings
from app.services.ai_client import check_ai_health

router = APIRouter(prefix="/admin", tags=["Admin"])
bearer_scheme = HTTPBearer()

KERNEL_DIR = Path(__file__).resolve().parents[4] / "aurum-ai"
KAGGLE_TOKEN = settings.KAGGLE_API_TOKEN
KERNEL_REF = "harishankardansena/aurum-ai"


class AdminLoginRequest(BaseModel):
    email: str
    password: str


def require_admin(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    try:
        payload = jwt.decode(credentials.credentials, settings.JWT_SECRET, algorithms=["HS256"])
        if payload.get("role") != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin token")


@router.post("/login")
async def admin_login(req: AdminLoginRequest):
    if (
        not settings.ADMIN_EMAIL
        or not settings.ADMIN_PASSWORD
        or req.email.strip().lower() != settings.ADMIN_EMAIL.strip().lower()
        or req.password != settings.ADMIN_PASSWORD
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials")
    token = jwt.encode({"role": "admin"}, settings.JWT_SECRET, algorithm="HS256")
    return {"admin_token": token}


@router.get("/status", dependencies=[Depends(require_admin)])
async def admin_status():
    online = False
    health_details = None
    try:
        health_details = await check_ai_health()
        online = True
    except Exception:
        pass

    env = os.environ.copy()
    env["KAGGLE_API_TOKEN"] = KAGGLE_TOKEN
    proc = subprocess.run(
        ["kaggle", "kernels", "status", KERNEL_REF],
        capture_output=True,
        text=True,
        env=env,
        timeout=15,
    )
    kaggle_status = proc.stdout.strip() or proc.stderr.strip()
    return {"online": online, "kaggle_status": kaggle_status, "health": health_details}


@router.post("/start-ai", dependencies=[Depends(require_admin)])
async def start_ai():
    if not KERNEL_DIR.exists():
        raise HTTPException(status_code=500, detail=f"Kernel folder not found: {KERNEL_DIR}")

    env = os.environ.copy()
    env["KAGGLE_API_TOKEN"] = KAGGLE_TOKEN
    proc = subprocess.run(
        ["kaggle", "kernels", "push", "-p", str(KERNEL_DIR)],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    if proc.returncode != 0:
        raise HTTPException(status_code=500, detail=proc.stderr or proc.stdout)
    return {"started": True, "message": proc.stdout.strip()}
