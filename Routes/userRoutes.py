from fastapi import APIRouter
from Controllers import userController
from Models.User import UserCreate, UserUpdate, UserResponse

router = APIRouter()

@router.post("/create", response_model=UserResponse)
async def create_user(user: UserCreate):
    return await userController.create_user(user)

@router.get("/count")
async def count_users():
    return await userController.count_users()

@router.get("/stats/active")
async def get_active_users():
    return await userController.get_active_users()

@router.get("/{id}", response_model=UserResponse)
async def get_user_by_id(id: str):
    return await userController.get_user_by_id(id)

@router.put("/{id}", response_model=UserResponse)
async def update_user(id: str, user: UserUpdate):
    return await userController.update_user(id, user)
