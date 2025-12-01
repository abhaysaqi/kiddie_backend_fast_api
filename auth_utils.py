import os
from datetime import datetime, timedelta

import jwt

# In real projects load from environment, here we fall back to a default for dev
SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "change-this-secret-in-production",
)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode["exp"] = expire
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


