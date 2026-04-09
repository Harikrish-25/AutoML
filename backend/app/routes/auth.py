import json
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from app.models.schemas import AuthResponse, UserCreate
from app.auth_utils import create_access_token, verify_password, get_current_user, get_password_hash

router = APIRouter()

BASE_DIR = Path(__file__).resolve().parent.parent
USERS_FILE = BASE_DIR / "users.json"

class LoginRequest(BaseModel):
    username: str
    password: str

def get_users():
    try:
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=4)

@router.post("/register", response_model=AuthResponse)
async def register(request: UserCreate):
    print(f"Register request received for: {request.username}")
    users = get_users()
    print(f"Existing users: {list(users.keys())}")
    if request.username in users:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered",
        )
    
    print("Hashing password...")
    hashed_password = get_password_hash(request.password)
    print("Password hashed, saving...")
    users[request.username] = {"hashed_password": hashed_password}
    save_users(users)
    print("User saved!")
    
    access_token = create_access_token(data={"sub": request.username})
    print(f"Token created: {access_token[:20]}...")
    return AuthResponse(access_token=access_token, user=request.username)

@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    users = get_users()
    user_data = users.get(request.username)
    
    if not user_data or not verify_password(request.password, user_data["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": request.username})
    return AuthResponse(access_token=access_token, user=request.username)

@router.get("/me")
async def get_me(current_user: str = Depends(get_current_user)):
    return {"username": current_user}
