from fastapi import APIRouter, Depends, HTTPException, Header
from passlib.context import CryptContext
from sqlalchemy.orm import Session
import jwt

from database.db import SessionLocal
from models.user import User
from schemas.user import UserCreate, UserLogin, TokenData, UserOut
from auth_utils import SECRET_KEY, ALGORITHM, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ---------------- DB dependency ----------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------- CURRENT USER (from JWT) ----------------
def get_current_user(
    authorization: str = Header(...), db: Session = Depends(get_db)
) -> UserOut:
    """
    Extract the current user from Authorization: Bearer <token>.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = authorization.split(" ", 1)[1]

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        token_data = TokenData(
            user_id=payload["user_id"],
            role=payload["role"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = db.query(User).filter(User.user_id == token_data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserOut.from_orm(user)


# ---------------- ADD ROLE (admin-only create user) ----------------
@router.post("/addrole")
def add_role(
    data: UserCreate,
    db: Session = Depends(get_db),
    current_admin: UserOut = Depends(get_current_user),
    ):
    # Only super-admin is allowed to create users / assign roles
    if current_admin.role != "super-admin":
        raise HTTPException(status_code=403, detail="Only super-admin can add roles")

    # Username must be unique
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    hashed_password = pwd_context.hash(data.password)

    new_user = User(
        fullname=data.fullname,
        username=data.username,
        hashed_password=hashed_password,
        role=data.role,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)  # get auto-generated user_id

    token = create_access_token(
        {"user_id": new_user.user_id, "role": new_user.role}    )

    return {
        "message": "User created successfully",
        "access_token": token,
        "userId": new_user.user_id,
        "role": new_user.role,
        "created_by": current_admin.username,
    }



# ---------------- LOGIN ----------------
@router.post("/login")
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    if not pwd_context.verify(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = create_access_token(
        {"user_id": user.user_id, "role": user.role}    )

    # Custom message for admin vs others
    if user.role == "super-admin":
        message = "Admin login successfully and token created"
    else:
        message = "Login successful and token created"

    return {
        "message": message,
        "access_token": token,
        "userId": user.user_id,
        "role": user.role,
    }


