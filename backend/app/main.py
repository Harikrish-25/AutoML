from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings
from app.models.schemas import AuthRequest, AuthResponse

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="AI-Powered AutoML Platform"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.AUTH_SECRET_KEY, algorithm=settings.AUTH_ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.AUTH_SECRET_KEY, algorithms=[settings.AUTH_ALGORITHM])
        username: Optional[str] = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return username

# Import routes at the end to avoid circular imports
from app.routes import upload, train, predict, download, auth

app.include_router(upload.router)
app.include_router(train.router)
app.include_router(predict.router)
app.include_router(download.router)
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])

@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "running"
    }

@app.on_event("startup")
async def startup_event():
    print("\n" + "="*70)
    print("PromptML Backend Started Successfully!")
    print("="*70)
    print(f"\nRegistered Endpoints:\n")
    
    for route in app.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            methods = ', '.join(sorted(route.methods))
            print(f"   {methods:20} {route.path}")
    
    print(f"\nAuth Endpoints: /api/auth/register, /api/auth/login")
    print(f"Training Endpoint: POST /api/train")
    print(f"Training Status: GET /api/jobs/{{job_id}}/status")
    print(f"Upload Endpoint: POST /api/upload")
    print(f"Prediction Endpoint: POST /api/predict/{{model_id}}")
    print(f"Download Endpoint: GET /api/download/{{model_id}}")
    print(f"\nServer: http://0.0.0.0:8000")
    print(f"Docs: http://localhost:8000/docs")
    print(f"Ollama: {settings.OLLAMA_BASE_URL}")
    print(f"Models: {settings.OLLAMA_MODEL}")
    print("="*70 + "\n")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/test")
async def test_endpoint():
    return {"message": "Backend is working!"}
