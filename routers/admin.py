from fastapi import APIRouter, Depends, HTTPException

from routers.auth import get_current_user
from schemas.user import UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/dashboard")
def admin_dashboard(current_user: UserOut = Depends(get_current_user)):
    if current_user.role != "super-admin":
        raise HTTPException(status_code=403, detail="Access denied: only super-admin")

    return {"message": "Welcome, super-admin!", "user": current_user}

