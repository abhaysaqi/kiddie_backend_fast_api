from fastapi import FastAPI
from fastapi.security import HTTPBearer

from database.db import Base, engine
from routers import auth, admin, roles, subscription_goals, meals, meal_categories, daily_meals

# Create database tables
Base.metadata.create_all(bind=engine)

# Security scheme for Swagger UI
security = HTTPBearer()

app = FastAPI(
    title="Kiddi Backend Auth API",
    description="API with JWT authentication",
)

app.include_router(auth.auth_router)  # /login
app.include_router(auth.router)  # /addrole
app.include_router(admin.dashboard_router)  # /dashboard
app.include_router(admin.router)  # /admins, /admins/{id}, etc.
app.include_router(roles.router)  # /roles, /roles/{id}, etc.
app.include_router(subscription_goals.router)  # /subscription-goals, /subscription-goals/{id}, etc.
app.include_router(meals.router)  # /meals, /meals/{id}, /meals/sort, etc.
app.include_router(meal_categories.router)  # /meal-categories, /meal-categories/{id}, etc.
app.include_router(daily_meals.router)  # /daily-meals calendar & per-day config


@app.get("/")
def read_root():
    return {"message": "FastAPI with JWT auth is running"}


