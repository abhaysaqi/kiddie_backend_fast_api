from fastapi import APIRouter, Depends, HTTPException, Header, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from sqlalchemy.orm import Session
import jwt

from database.db import SessionLocal
from models.user import User
from schemas.user import (
    UserCreate, 
    UserLogin, 
    TokenData, 
    UserOut,
    LoginResponse,
    LoginData,
    AddRoleResponse,
    AddRoleData,
)
from auth_utils import SECRET_KEY, ALGORITHM, create_access_token

router = APIRouter(tags=["admin"])
auth_router = APIRouter(tags=["auth"])
security = HTTPBearer()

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
    credentials: HTTPAuthorizationCredentials = Security(security),
    db: Session = Depends(get_db)
) -> UserOut:
    """
    Extract the current user from Authorization: Bearer <token>.
    Validates token and fetches user from database.
    """
    token = credentials.credentials

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        role = payload.get("role")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Token missing user_id")
            
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token validation failed: {str(e)}")

    # Fetch user from database using user_id from token
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=404, 
            detail=f"User with user_id {user_id} not found in database. Please login again."
        )

    return UserOut.from_orm(user)


# ---------------- ADD ROLE (admin-only create user) ----------------
@router.post("/addrole", dependencies=[Depends(security)])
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
        created_by=current_admin.username,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)  # get auto-generated user_id

    token = create_access_token(
        {"user_id": new_user.user_id, "role": new_user.role}    )

    return AddRoleResponse(
        message="User created successfully",
        data=AddRoleData(
            access_token=token,
            userId=new_user.user_id,
            role=new_user.role,
            created_by=current_admin.username,
        )
    )



# ---------------- LOGIN ----------------
@auth_router.post("/login")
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

    return LoginResponse(
        message=message,
        data=LoginData(
            access_token=token,
            userId=user.user_id,
            role=user.role,
        )
    )