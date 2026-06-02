from fastapi import APIRouter
from app.api.v1.endpoints import auth, restaurants, bookings

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(restaurants.router)
api_router.include_router(bookings.router)
