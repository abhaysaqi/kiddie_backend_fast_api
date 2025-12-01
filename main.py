from fastapi import FastAPI

from database.db import Base, engine
from routers import auth, admin

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Kiddi Backend Auth API")

app.include_router(auth.router)
app.include_router(admin.router)


@app.get("/")
def read_root():
    return {"message": "FastAPI with JWT auth is running"}


