# 6. Backend Application Implementation

This section details the backend FastAPI application structure, service implementations, authentication middleware, and data repositories.

---

## 6.1 Project Structure

### 6.1.1 Directory Layout

Restructure `skill-search/backend/` to:

```
skill-search/backend/
├── main.py                         # FastAPI app entry point
├── config.py                       # Application settings (Pydantic)
├── Dockerfile                      # Docker image definition
├── requirements.txt                # Python dependencies
├── api/
│   ├── __init__.py
│   ├── models.py                   # Pydantic request/response models
│   └── routes.py                   # API route handlers
├── middleware/
│   ├── __init__.py
│   ├── auth.py                     # Cognito JWT validation
│   └── logging.py                  # Request/response logging
├── services/
│   ├── __init__.py
│   ├── skills_service.py           # Skills master management with cache
│   ├── user_service.py             # User profile management
│   ├── search_service.py           # Search orchestration
│   ├── embeddings_service.py       # Embeddings generation coordination
│   ├── scoring.py                  # Scoring algorithm (existing)
│   └── vector_search.py            # S3 Vector Index integration (existing)
├── repositories/
│   ├── __init__.py
│   ├── dynamodb_repository.py      # Base DynamoDB repository
│   ├── user_repository.py          # Users table operations
│   ├── embeddings_jobs_repository.py  # Embeddings jobs table operations
│   └── s3_repository.py            # S3 data bucket operations
├── workers/
│   ├── __init__.py
│   └── embeddings_worker.py        # Background embeddings generation
├── utils/
│   ├── __init__.py
│   ├── cache.py                    # In-memory TTL cache
│   ├── logger.py                   # Structured logging setup
│   └── exceptions.py               # Custom exception classes
└── tests/
    ├── __init__.py
    ├── test_skills_service.py
    ├── test_user_service.py
    ├── test_search_service.py
    └── test_scoring.py
```

---

### 6.1.2 Key Files & Responsibilities

| File | Responsibility |
|------|----------------|
| `main.py` | FastAPI app initialization, lifespan management, middleware registration, CORS |
| `config.py` | Environment variables, AWS settings, Cognito configuration |
| `api/models.py` | Pydantic models for request/response validation |
| `api/routes.py` | HTTP route handlers, endpoint definitions |
| `middleware/auth.py` | JWT token validation, user context extraction |
| `services/skills_service.py` | Skills master CRUD, in-memory caching with 5-minute TTL |
| `services/user_service.py` | User profile CRUD, skill rating updates |
| `services/search_service.py` | Search orchestration (vector search + scoring + ranking) |
| `repositories/user_repository.py` | DynamoDB Users table access patterns |
| `repositories/s3_repository.py` | S3 data bucket read/write operations |
| `utils/cache.py` | Generic TTL cache implementation |
| `workers/embeddings_worker.py` | ECS task for async embeddings generation |

---

## 6.2 Application Configuration

### 6.2.1 Settings Class

**File**: `skill-search/backend/config.py`

**Requirements**:
1. Update existing `Settings` class to include all production configurations
2. Remove `AWS_PROFILE` fallback logic (use IAM role in ECS)
3. Add Cognito settings
4. Add cache TTL configuration
5. Add pagination defaults

**Updated Configuration**:

```python
from pydantic_settings import BaseSettings
from typing import Optional, List
from functools import lru_cache

class Settings(BaseSettings):
    # Environment
    ENVIRONMENT: str = "dev"  # dev, tst, prd
    
    # AWS Configuration
    AWS_REGION: str = "ap-southeast-2"
    
    # S3 Configuration
    DATA_BUCKET: str
    VECTOR_BUCKET: str
    
    # DynamoDB Configuration
    USERS_TABLE: str
    EMBEDDINGS_JOBS_TABLE: str
    
    # Cognito Configuration
    COGNITO_USER_POOL_ID: str
    COGNITO_CLIENT_ID: str
    COGNITO_REGION: str = "ap-southeast-2"
    
    # CORS Configuration
    CORS_ORIGINS: str = "http://localhost:3000"  # Comma-separated list
    
    # Cache Configuration
    SKILLS_CACHE_TTL: int = 300  # 5 minutes in seconds
    CONFIG_CACHE_TTL: int = 300  # 5 minutes in seconds
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # Search Configuration
    DEFAULT_SEARCH_LIMIT: int = 50
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS_ORIGINS into list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()
```

**Acceptance Criteria**:
- ✅ All environment variables defined in Section 5.3.2 are included
- ✅ CORS origins support multiple domains (comma-separated)
- ✅ Cache TTL configurable per resource type
- ✅ Settings are cached with `@lru_cache()` decorator
- ✅ No AWS_PROFILE references (IAM role only)

---

### 6.2.2 Environment Variable Loading

**ECS Task Definition** (environment variables set in CDK):
- All required variables injected at deployment time
- No `.env` file in container

**Local Development** (`.env` file):
```bash
# Create .env file for local development only
ENVIRONMENT=dev
AWS_REGION=ap-southeast-2
DATA_BUCKET=skills-app-data-dev-abc123
VECTOR_BUCKET=skills-vectors-1760324372-ap-southeast-2
USERS_TABLE=skills-app-users-dev
EMBEDDINGS_JOBS_TABLE=skills-app-embeddings-jobs-dev
COGNITO_USER_POOL_ID=ap-southeast-2_XXXXXXXXX
COGNITO_CLIENT_ID=1234567890abcdefghijk
COGNITO_REGION=ap-southeast-2
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

**Note**: `.env` file should be in `.gitignore`.

---

## 6.3 FastAPI Application Setup

### 6.3.1 Main Application File

**File**: `skill-search/backend/main.py`

**Requirements**:
1. Update existing FastAPI app initialization
2. Add lifespan context manager for startup/shutdown
3. Register authentication middleware
4. Configure CORS with dynamic origins from settings
5. Remove static file mounting (frontend now on S3/CloudFront)
6. Add health check endpoint

**Updated Implementation**:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from api import routes
from middleware.auth import AuthMiddleware
from middleware.logging import LoggingMiddleware
from config import get_settings
from utils.logger import setup_logger
from services.skills_service import SkillsService
from repositories.s3_repository import S3Repository
import boto3

logger = setup_logger(__name__)
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management (startup/shutdown)."""
    logger.info(f"Starting Skills App - {settings.ENVIRONMENT} environment")
    
    # Startup: Initialize services
    s3_client = boto3.client("s3", region_name=settings.AWS_REGION)
    s3_repo = S3Repository(s3_client, settings.DATA_BUCKET)
    
    skills_service = SkillsService(s3_repo)
    await skills_service.initialize()  # Preload cache
    
    # Store in app state for dependency injection
    app.state.skills_service = skills_service
    
    logger.info("Application startup complete")
    
    yield  # Application is running
    
    # Shutdown: Cleanup
    logger.info("Application shutdown initiated")
    # Add cleanup logic here if needed

# Create FastAPI app
app = FastAPI(
    title="Skills App API",
    description="Backend API for Skills Selector & Search application",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Middleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(AuthMiddleware)

# Include routers
app.include_router(routes.router, prefix="/api")

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for ALB target group."""
    return {"status": "healthy", "environment": settings.ENVIRONMENT}

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Skills App API",
        "version": "2.0.0",
        "docs": "/docs"
    }
```

**Changes from Current**:
- ✅ Remove `app.mount("/", StaticFiles(directory="frontend/build"), name="frontend")` (frontend now on CloudFront)
- ✅ Add `lifespan` context manager for preloading skills cache
- ✅ Add authentication middleware (Section 6.4)
- ✅ Add logging middleware (Section 6.4)
- ✅ Configure CORS from settings
- ✅ Add `/health` endpoint for ALB health checks

---

### 6.3.2 API Router Configuration

**File**: `skill-search/backend/api/routes.py`

**Requirements**:
1. Update existing `/search` endpoint to use new service architecture
2. Add new endpoints from Section 4 (skills, users, config, admin)
3. Apply authentication dependencies to protected endpoints
4. Apply admin authorization to admin endpoints

**Router Structure**:

```python
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from typing import List, Optional
from api.models import *
from middleware.auth import get_current_user, require_admin, User as AuthUser
from services import (
    SkillsService,
    UserService,
    SearchService,
    EmbeddingsService
)
from repositories import UserRepository, EmbeddingsJobsRepository, S3Repository
from config import get_settings
import boto3

router = APIRouter()
settings = get_settings()

# Dependency injection helpers
def get_skills_service(request: Request) -> SkillsService:
    """Get SkillsService from app state."""
    return request.app.state.skills_service

def get_user_service() -> UserService:
    """Create UserService instance."""
    dynamodb = boto3.resource("dynamodb", region_name=settings.AWS_REGION)
    user_repo = UserRepository(dynamodb, settings.USERS_TABLE)
    return UserService(user_repo)

def get_search_service(
    skills_service: SkillsService = Depends(get_skills_service)
) -> SearchService:
    """Create SearchService instance."""
    # Initialize all dependencies
    s3_client = boto3.client("s3", region_name=settings.AWS_REGION)
    dynamodb = boto3.resource("dynamodb", region_name=settings.AWS_REGION)
    
    user_repo = UserRepository(dynamodb, settings.USERS_TABLE)
    
    return SearchService(
        skills_service=skills_service,
        user_repository=user_repo,
        vector_bucket=settings.VECTOR_BUCKET,
        s3_client=s3_client,
    )

# Skills Endpoints
@router.get("/skills", response_model=SkillsResponse)
async def get_skills(
    skills_service: SkillsService = Depends(get_skills_service),
):
    """Get complete skills taxonomy."""
    skills = await skills_service.get_skills()
    return SkillsResponse(skills=skills)

@router.get("/skills/flat", response_model=FlatSkillsResponse)
async def get_flat_skills(
    skills_service: SkillsService = Depends(get_skills_service),
):
    """Get flattened list of all skills."""
    skills = await skills_service.get_flat_skills()
    return FlatSkillsResponse(skills=skills)

# ... (continue with all endpoints from Section 4)
```

**Acceptance Criteria**:
- ✅ All 11 endpoints from Section 4 implemented
- ✅ Authentication dependencies applied correctly
- ✅ Dependency injection pattern used for services
- ✅ Pydantic models used for request/response validation
- ✅ Proper error handling with HTTPException

---

## 6.4 Authentication Middleware

### 6.4.1 JWT Validation

**File**: `skill-search/backend/middleware/auth.py`

**Requirements**:
1. Validate JWT tokens from `Authorization: Bearer <token>` header
2. Verify token signature using Cognito public keys (JWKS)
3. Verify token expiration, issuer, and audience
4. Extract user email and groups from token claims
5. Provide dependency functions for protected routes

**Implementation**:

```python
from fastapi import Request, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError, jwk
from jose.utils import base64url_decode
import requests
from typing import Optional, List
from functools import lru_cache
from config import get_settings
from utils.logger import setup_logger
from pydantic import BaseModel

logger = setup_logger(__name__)
settings = get_settings()
security = HTTPBearer()

class User(BaseModel):
    """Authenticated user context."""
    email: str
    username: str
    groups: List[str] = []
    
    @property
    def is_admin(self) -> bool:
        """Check if user is in admins group."""
        return "admins" in self.groups

@lru_cache()
def get_cognito_jwks() -> dict:
    """Fetch Cognito public keys (cached)."""
    jwks_url = (
        f"https://cognito-idp.{settings.COGNITO_REGION}.amazonaws.com/"
        f"{settings.COGNITO_USER_POOL_ID}/.well-known/jwks.json"
    )
    response = requests.get(jwks_url)
    response.raise_for_status()
    return response.json()

def verify_jwt(token: str) -> dict:
    """Verify JWT token and return claims."""
    try:
        # Get JWKS
        jwks = get_cognito_jwks()
        
        # Get token header to find correct key
        headers = jwt.get_unverified_headers(token)
        kid = headers["kid"]
        
        # Find matching key
        key = next((k for k in jwks["keys"] if k["kid"] == kid), None)
        if not key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: Key not found"
            )
        
        # Verify signature and claims
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=settings.COGNITO_CLIENT_ID,
            issuer=f"https://cognito-idp.{settings.COGNITO_REGION}.amazonaws.com/{settings.COGNITO_USER_POOL_ID}",
        )
        
        return claims
        
    except JWTError as e:
        logger.warning(f"JWT validation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}"
        )

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> User:
    """Dependency to get authenticated user from JWT token."""
    token = credentials.credentials
    claims = verify_jwt(token)
    
    # Extract user info from claims
    email = claims.get("email")
    username = claims.get("cognito:username", email)
    groups = claims.get("cognito:groups", [])
    
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email not found in token"
        )
    
    return User(email=email, username=username, groups=groups)

async def require_admin(user: User = Depends(get_current_user)) -> User:
    """Dependency to require admin privileges."""
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return user

# Optional authentication (for endpoints that work with/without auth)
async def get_current_user_optional(
    request: Request,
) -> Optional[User]:
    """Dependency to get authenticated user if token present, otherwise None."""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    try:
        token = auth_header.split(" ")[1]
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        return await get_current_user(credentials)
    except HTTPException:
        return None
```

**Acceptance Criteria**:
- ✅ JWT signature validated using Cognito JWKS
- ✅ Token expiration checked
- ✅ Issuer and audience verified
- ✅ User email and groups extracted from claims
- ✅ `get_current_user` dependency raises 401 if invalid token
- ✅ `require_admin` dependency raises 403 if not admin
- ✅ `get_current_user_optional` returns None if no token (no exception)
- ✅ JWKS cached to minimize external requests

---

### 6.4.2 Middleware Registration

**File**: `skill-search/backend/middleware/__init__.py`

```python
from .auth import get_current_user, require_admin, get_current_user_optional, User
from .logging import LoggingMiddleware

__all__ = [
    "get_current_user",
    "require_admin", 
    "get_current_user_optional",
    "User",
    "LoggingMiddleware",
]
```

---

### 6.4.3 Logging Middleware

**File**: `skill-search/backend/middleware/logging.py`

**Requirements**:
1. Log all incoming requests (method, path, client IP)
2. Log response status and duration
3. Log user email if authenticated
4. Exclude health check endpoint from logs (reduce noise)

**Implementation**:

```python
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from utils.logger import setup_logger
import time

logger = setup_logger(__name__)

class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log all requests and responses."""
    
    async def dispatch(self, request: Request, call_next):
        # Skip logging for health checks
        if request.url.path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)
        
        # Log request
        start_time = time.time()
        client_ip = request.client.host if request.client else "unknown"
        
        # Get user email if authenticated
        user_email = "anonymous"
        auth_header = request.headers.get("Authorization")
        if auth_header:
            # Extract from middleware context if available
            user_email = getattr(request.state, "user_email", "authenticated")
        
        logger.info(
            f"Request: {request.method} {request.url.path} | "
            f"Client: {client_ip} | User: {user_email}"
        )
        
        # Process request
        response = await call_next(request)
        
        # Log response
        duration = time.time() - start_time
        logger.info(
            f"Response: {response.status_code} | "
            f"Duration: {duration:.3f}s | "
            f"Path: {request.url.path}"
        )
        
        return response
```

**Acceptance Criteria**:
- ✅ All requests logged with method, path, client IP
- ✅ User email logged if authenticated
- ✅ Response status and duration logged
- ✅ Health check endpoint excluded from logs
- ✅ Structured log format for CloudWatch parsing

---

## 6.5 Core Services

### 6.5.1 Skills Service (with TTL Cache)

**File**: `skill-search/backend/services/skills_service.py`

**Requirements**:
1. Load skills master from S3 on initialization
2. Cache skills master in memory with 5-minute TTL
3. Provide method to get full taxonomy and flattened list
4. Provide method to force cache refresh (for admin API)
5. Handle S3 version changes (detect and refresh)

**Implementation**:

```python
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from repositories.s3_repository import S3Repository
from utils.cache import TTLCache
from utils.logger import setup_logger
from utils.exceptions import SkillsNotFoundError
import json

logger = setup_logger(__name__)

class SkillsService:
    """Service for managing skills master data with TTL cache."""
    
    def __init__(self, s3_repository: S3Repository, cache_ttl: int = 300):
        self.s3_repo = s3_repository
        self.cache_ttl = cache_ttl
        self._cache = TTLCache(ttl=cache_ttl)
        self._config_cache = TTLCache(ttl=cache_ttl)
    
    async def initialize(self):
        """Preload cache on startup."""
        logger.info("Preloading skills cache...")
        await self.get_skills()
        await self.get_skill_levels()
        await self.get_skill_ratings()
        logger.info("Skills cache preloaded successfully")
    
    async def get_skills(self, force_refresh: bool = False) -> Dict:
        """Get skills taxonomy (cached)."""
        cache_key = "skills_master"
        
        if force_refresh:
            self._cache.delete(cache_key)
        
        cached = self._cache.get(cache_key)
        if cached is not None:
            logger.debug("Returning cached skills master")
            return cached
        
        # Load from S3
        logger.info("Loading skills master from S3")
        try:
            content = await self.s3_repo.get_object("skills/skills-master.json")
            skills = json.loads(content)
            
            # Cache the result
            self._cache.set(cache_key, skills)
            
            return skills
        except Exception as e:
            logger.error(f"Failed to load skills master: {str(e)}")
            raise SkillsNotFoundError("Failed to load skills master")
    
    async def get_flat_skills(self, force_refresh: bool = False) -> List[Dict]:
        """Get flattened list of all skills."""
        skills_taxonomy = await self.get_skills(force_refresh=force_refresh)
        return self._flatten_skills(skills_taxonomy)
    
    def _flatten_skills(self, taxonomy: Dict, parent_path: str = "") -> List[Dict]:
        """Recursively flatten skills taxonomy."""
        result = []
        
        for category_key, category_data in taxonomy.items():
            category_name = category_data.get("name", category_key)
            category_path = f"{parent_path}/{category_name}" if parent_path else category_name
            
            # Add category itself if it has an ID
            if "id" in category_data:
                result.append({
                    "id": category_data["id"],
                    "name": category_name,
                    "path": category_path,
                    "type": "category"
                })
            
            # Process subcategories
            if "subcategories" in category_data:
                result.extend(
                    self._flatten_skills(category_data["subcategories"], category_path)
                )
            
            # Process skills
            if "skills" in category_data:
                for skill in category_data["skills"]:
                    result.append({
                        "id": skill["id"],
                        "name": skill["name"],
                        "path": f"{category_path}/{skill['name']}",
                        "type": "skill"
                    })
        
        return result
    
    async def get_skill_by_id(self, skill_id: str) -> Optional[Dict]:
        """Find skill by ID in taxonomy."""
        flat_skills = await self.get_flat_skills()
        return next((s for s in flat_skills if s["id"] == skill_id), None)
    
    async def get_skill_levels(self, force_refresh: bool = False) -> Dict:
        """Get skill levels mapping (cached)."""
        cache_key = "skill_levels"
        
        if force_refresh:
            self._config_cache.delete(cache_key)
        
        cached = self._config_cache.get(cache_key)
        if cached is not None:
            return cached
        
        # Load from S3
        logger.info("Loading skill levels from S3")
        content = await self.s3_repo.get_object("config/skill-levels-mapping.json")
        levels = json.loads(content)
        
        self._config_cache.set(cache_key, levels)
        return levels
    
    async def get_skill_ratings(self, force_refresh: bool = False) -> Dict:
        """Get skill ratings mapping (cached)."""
        cache_key = "skill_ratings"
        
        if force_refresh:
            self._config_cache.delete(cache_key)
        
        cached = self._config_cache.get(cache_key)
        if cached is not None:
            return cached
        
        # Load from S3
        logger.info("Loading skill ratings from S3")
        content = await self.s3_repo.get_object("config/skill-ratings-mapping.json")
        ratings = json.loads(content)
        
        self._config_cache.set(cache_key, ratings)
        return ratings
    
    async def update_skills(self, skills: Dict) -> Dict:
        """Update skills master (admin only)."""
        # Validate structure (basic check)
        if not isinstance(skills, dict):
            raise ValueError("Skills must be a dictionary")
        
        # Save to S3 (with versioning)
        content = json.dumps(skills, indent=2)
        await self.s3_repo.put_object("skills/skills-master.json", content)
        
        # Force cache refresh
        self._cache.delete("skills_master")
        
        logger.info("Skills master updated successfully")
        return await self.get_skills(force_refresh=True)
```

**Acceptance Criteria**:
- ✅ Skills master loaded from S3 on first access
- ✅ Cached for 5 minutes (configurable TTL)
- ✅ `force_refresh` parameter bypasses cache
- ✅ Flattened skills list generated on demand
- ✅ Skill levels and ratings also cached
- ✅ Update method saves to S3 and invalidates cache
- ✅ Error handling for S3 failures

---

### 6.5.2 User Service

**File**: `skill-search/backend/services/user_service.py`

**Requirements**:
1. Get user profile by email
2. Update user profile (name, skills)
3. Update user skill ratings
4. Create new user profile
5. Handle sparse GSI updates (add/remove skillId)

**Implementation**:

```python
from typing import Dict, List, Optional
from repositories.user_repository import UserRepository
from utils.logger import setup_logger
from utils.exceptions import UserNotFoundError
from datetime import datetime

logger = setup_logger(__name__)

class UserService:
    """Service for managing user profiles."""
    
    def __init__(self, user_repository: UserRepository):
        self.user_repo = user_repository
    
    async def get_user_profile(self, email: str) -> Dict:
        """Get user profile by email."""
        user = await self.user_repo.get_user(email)
        if not user:
            raise UserNotFoundError(f"User not found: {email}")
        return user
    
    async def get_or_create_user(self, email: str, name: Optional[str] = None) -> Dict:
        """Get existing user or create new profile."""
        user = await self.user_repo.get_user(email)
        if user:
            return user
        
        # Create new user
        logger.info(f"Creating new user profile: {email}")
        return await self.create_user(email, name)
    
    async def create_user(self, email: str, name: Optional[str] = None) -> Dict:
        """Create new user profile."""
        user_data = {
            "email": email,
            "name": name or email.split("@")[0],
            "skills": [],
            "createdAt": datetime.utcnow().isoformat(),
            "updatedAt": datetime.utcnow().isoformat(),
        }
        
        await self.user_repo.create_user(user_data)
        logger.info(f"User profile created: {email}")
        
        return user_data
    
    async def update_user_profile(
        self,
        email: str,
        name: Optional[str] = None,
    ) -> Dict:
        """Update user profile fields."""
        updates = {}
        
        if name is not None:
            updates["name"] = name
        
        if updates:
            updates["updatedAt"] = datetime.utcnow().isoformat()
            await self.user_repo.update_user(email, updates)
            logger.info(f"User profile updated: {email}")
        
        return await self.get_user_profile(email)
    
    async def update_user_skills(self, email: str, skills: List[Dict]) -> Dict:
        """Replace user's skills list."""
        # Validate skills format
        for skill in skills:
            if "skillId" not in skill:
                raise ValueError("Each skill must have skillId")
        
        # Get current skills to determine GSI changes
        current_user = await self.user_repo.get_user(email)
        current_skill_ids = {s["skillId"] for s in current_user.get("skills", [])} if current_user else set()
        new_skill_ids = {s["skillId"] for s in skills}
        
        # Determine skills to add/remove for GSI
        skills_to_add = new_skill_ids - current_skill_ids
        skills_to_remove = current_skill_ids - new_skill_ids
        
        # Update user document
        updates = {
            "skills": skills,
            "updatedAt": datetime.utcnow().isoformat(),
        }
        
        await self.user_repo.update_user(email, updates)
        
        logger.info(
            f"User skills updated: {email} | "
            f"Added: {len(skills_to_add)} | Removed: {len(skills_to_remove)}"
        )
        
        return await self.get_user_profile(email)
    
    async def add_user_skill(self, email: str, skill: Dict) -> Dict:
        """Add single skill to user's profile."""
        user = await self.get_user_profile(email)
        
        # Check if skill already exists
        existing_skills = user.get("skills", [])
        if any(s["skillId"] == skill["skillId"] for s in existing_skills):
            logger.warning(f"Skill already exists for user: {email}, {skill['skillId']}")
            return user
        
        # Add skill
        existing_skills.append(skill)
        return await self.update_user_skills(email, existing_skills)
    
    async def remove_user_skill(self, email: str, skill_id: str) -> Dict:
        """Remove skill from user's profile."""
        user = await self.get_user_profile(email)
        
        # Remove skill
        existing_skills = user.get("skills", [])
        updated_skills = [s for s in existing_skills if s["skillId"] != skill_id]
        
        if len(updated_skills) == len(existing_skills):
            logger.warning(f"Skill not found for user: {email}, {skill_id}")
            return user
        
        return await self.update_user_skills(email, updated_skills)
    
    async def search_users_by_skill(
        self,
        skill_id: str,
        min_level: Optional[int] = None,
        limit: int = 100
    ) -> List[Dict]:
        """Find users with specific skill (uses GSI)."""
        users = await self.user_repo.query_users_by_skill(skill_id, limit=limit)
        
        # Filter by level if specified
        if min_level is not None:
            filtered_users = []
            for user in users:
                user_skill = next(
                    (s for s in user.get("skills", []) if s["skillId"] == skill_id),
                    None
                )
                if user_skill and user_skill.get("level", 0) >= min_level:
                    filtered_users.append(user)
            users = filtered_users
        
        logger.info(f"Found {len(users)} users with skill: {skill_id}")
        return users
```

**Acceptance Criteria**:
- ✅ Get user profile by email (404 if not found)
- ✅ Create new user profile with default fields
- ✅ Update user name
- ✅ Replace entire skills list (handles GSI sparse index)
- ✅ Add/remove individual skills
- ✅ Search users by skill using GSI
- ✅ Filter by minimum skill level
- ✅ Proper error handling and logging

---

### 6.5.3 Search Service

**File**: `skill-search/backend/services/search_service.py`

**Requirements**:
1. Orchestrate search across required skills and nice-to-have skills
2. Integrate vector search (existing `vector_search.py`)
3. Integrate scoring algorithm (existing `scoring.py`)
4. Deduplicate and rank results
5. Return paginated results

**Implementation**:

```python
from typing import List, Dict, Optional
from services.skills_service import SkillsService
from repositories.user_repository import UserRepository
from services.vector_search import VectorSearchService
from services.scoring import calculate_match_score
from utils.logger import setup_logger

logger = setup_logger(__name__)

class SearchService:
    """Service for orchestrating user search."""
    
    def __init__(
        self,
        skills_service: SkillsService,
        user_repository: UserRepository,
        vector_bucket: str,
        s3_client,
    ):
        self.skills_service = skills_service
        self.user_repo = user_repository
        self.vector_search = VectorSearchService(s3_client, vector_bucket)
    
    async def search_users(
        self,
        required_skills: List[str],
        nice_to_have_skills: List[str] = [],
        limit: int = 50,
    ) -> List[Dict]:
        """Search for users matching skill requirements."""
        logger.info(
            f"Starting search | Required: {len(required_skills)} | "
            f"Nice-to-have: {len(nice_to_have_skills)}"
        )
        
        # 1. Vector search for similar profiles
        all_skill_ids = required_skills + nice_to_have_skills
        vector_matches = await self.vector_search.search_similar_profiles(
            skill_ids=all_skill_ids,
            top_k=limit * 2  # Get more candidates for filtering
        )
        
        candidate_emails = [match["email"] for match in vector_matches]
        
        # 2. Get full user profiles
        users = []
        for email in candidate_emails:
            try:
                user = await self.user_repo.get_user(email)
                if user:
                    users.append(user)
            except Exception as e:
                logger.warning(f"Failed to fetch user {email}: {str(e)}")
        
        # 3. Get skills metadata for scoring
        skills_metadata = {}
        flat_skills = await self.skills_service.get_flat_skills()
        for skill in flat_skills:
            skills_metadata[skill["id"]] = skill
        
        # 4. Score each user
        scored_users = []
        for user in users:
            score_result = calculate_match_score(
                user_skills=user.get("skills", []),
                required_skills=required_skills,
                nice_to_have_skills=nice_to_have_skills,
                skills_metadata=skills_metadata,
            )
            
            scored_users.append({
                "user": user,
                "score": score_result["total_score"],
                "breakdown": score_result,
            })
        
        # 5. Filter users without required skills coverage
        filtered_users = [
            u for u in scored_users
            if u["breakdown"]["required_coverage"] == 100.0
        ]
        
        # If no perfect matches, return best partial matches
        if not filtered_users:
            logger.info("No perfect matches found, returning partial matches")
            filtered_users = sorted(
                scored_users,
                key=lambda x: x["breakdown"]["required_coverage"],
                reverse=True
            )[:limit]
        
        # 6. Sort by total score and limit results
        filtered_users.sort(key=lambda x: x["score"], reverse=True)
        results = filtered_users[:limit]
        
        logger.info(f"Search completed | Results: {len(results)}")
        
        return [
            {
                "email": r["user"]["email"],
                "name": r["user"].get("name", r["user"]["email"]),
                "skills": r["user"].get("skills", []),
                "matchScore": r["score"],
                "requiredCoverage": r["breakdown"]["required_coverage"],
                "niceToHaveCoverage": r["breakdown"]["nice_to_have_coverage"],
                "averageExpertise": r["breakdown"]["average_expertise"],
            }
            for r in results
        ]
```

**Acceptance Criteria**:
- ✅ Vector search integrated for candidate discovery
- ✅ User profiles fetched from DynamoDB
- ✅ Skills metadata loaded from skills service cache
- ✅ Scoring algorithm applied to each candidate
- ✅ Results filtered to 100% required coverage (or best partial)
- ✅ Results sorted by total score
- ✅ Results limited to requested count
- ✅ Response includes score breakdown

**Note**: Scoring algorithm in `skill-search/backend/services/scoring.py` remains unchanged (already implemented in current MVP).

---

### 6.5.4 Embeddings Service

**File**: `skill-search/backend/services/embeddings_service.py`

**Requirements**:
1. Trigger embeddings generation job (ECS RunTask)
2. Create job record in EmbeddingsJobs table
3. Monitor job status
4. Handle job completion/failure

**Implementation**:

```python
from typing import Dict, Optional
import boto3
import uuid
from datetime import datetime, timedelta
from repositories.embeddings_jobs_repository import EmbeddingsJobsRepository
from config import get_settings
from utils.logger import setup_logger

logger = setup_logger(__name__)
settings = get_settings()

class EmbeddingsService:
    """Service for managing embeddings generation jobs."""
    
    def __init__(
        self,
        jobs_repository: EmbeddingsJobsRepository,
        ecs_client=None,
    ):
        self.jobs_repo = jobs_repository
        self.ecs_client = ecs_client or boto3.client("ecs", region_name=settings.AWS_REGION)
    
    async def trigger_embeddings_generation(
        self,
        triggered_by: str,
        reason: Optional[str] = None,
    ) -> Dict:
        """Trigger embeddings generation via ECS task."""
        job_id = str(uuid.uuid4())
        
        # Create job record
        job_data = {
            "jobId": job_id,
            "status": "PENDING",
            "triggeredBy": triggered_by,
            "reason": reason or "Manual trigger",
            "startedAt": datetime.utcnow().isoformat(),
            "expiresAt": int((datetime.utcnow() + timedelta(days=30)).timestamp()),
        }
        
        await self.jobs_repo.create_job(job_data)
        logger.info(f"Created embeddings job: {job_id}")
        
        # Trigger ECS task
        try:
            # Get ECS configuration from environment or settings
            cluster_name = f"skills-app-{settings.ENVIRONMENT}"
            task_definition = f"skills-app-embeddings-worker-{settings.ENVIRONMENT}"
            
            # TODO: Get actual subnet IDs and security group ID from CDK outputs
            # For now, these would be passed as environment variables or fetched from SSM
            
            response = self.ecs_client.run_task(
                cluster=cluster_name,
                taskDefinition=task_definition,
                launchType="FARGATE",
                networkConfiguration={
                    "awsvpcConfiguration": {
                        "subnets": ["subnet-xxx", "subnet-yyy"],  # TODO: from config
                        "securityGroups": ["sg-xxx"],  # TODO: from config
                        "assignPublicIp": "DISABLED",
                    }
                },
                overrides={
                    "containerOverrides": [{
                        "name": "embeddings-worker",
                        "environment": [
                            {"name": "JOB_ID", "value": job_id},
                        ]
                    }]
                },
            )
            
            # Update job with task ARN
            task_arn = response["tasks"][0]["taskArn"]
            await self.jobs_repo.update_job(job_id, {
                "status": "RUNNING",
                "taskArn": task_arn,
            })
            
            logger.info(f"Started ECS task for job {job_id}: {task_arn}")
            
            return await self.get_job_status(job_id)
            
        except Exception as e:
            logger.error(f"Failed to start ECS task: {str(e)}")
            await self.jobs_repo.update_job(job_id, {
                "status": "FAILED",
                "error": str(e),
                "completedAt": datetime.utcnow().isoformat(),
            })
            raise
    
    async def get_job_status(self, job_id: str) -> Dict:
        """Get embeddings job status."""
        job = await self.jobs_repo.get_job(job_id)
        if not job:
            raise ValueError(f"Job not found: {job_id}")
        return job
    
    async def list_recent_jobs(self, limit: int = 10) -> list[Dict]:
        """List recent embeddings jobs."""
        return await self.jobs_repo.list_jobs(limit=limit)
    
    async def mark_job_completed(
        self,
        job_id: str,
        embeddings_file_key: str,
        total_embeddings: int,
    ):
        """Mark job as completed (called by worker)."""
        await self.jobs_repo.update_job(job_id, {
            "status": "COMPLETED",
            "completedAt": datetime.utcnow().isoformat(),
            "embeddingsFileKey": embeddings_file_key,
            "totalEmbeddings": total_embeddings,
        })
        logger.info(f"Job completed: {job_id} | Embeddings: {total_embeddings}")
    
    async def mark_job_failed(self, job_id: str, error: str):
        """Mark job as failed (called by worker)."""
        await self.jobs_repo.update_job(job_id, {
            "status": "FAILED",
            "completedAt": datetime.utcnow().isoformat(),
            "error": error,
        })
        logger.error(f"Job failed: {job_id} | Error: {error}")
```

**Acceptance Criteria**:
- ✅ Creates job record in DynamoDB before starting task
- ✅ Triggers ECS Fargate task with job ID parameter
- ✅ Updates job status when task starts
- ✅ Provides methods for worker to update job status
- ✅ Lists recent jobs for admin UI
- ✅ Handles task start failures gracefully
- ✅ Sets TTL for automatic job record cleanup (30 days)

**Note**: Network configuration (subnet IDs, security group) should be passed via environment variables set by CDK deployment.

---

## 6.6 Data Repositories

### 6.6.1 DynamoDB Base Repository

**File**: `skill-search/backend/repositories/dynamodb_repository.py`

**Requirements**:
1. Base class for DynamoDB operations
2. Standard CRUD methods
3. Query helper methods
4. Error handling

**Implementation**:

```python
from typing import Dict, List, Optional, Any
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError
from utils.logger import setup_logger
from utils.exceptions import RepositoryError

logger = setup_logger(__name__)

class DynamoDBRepository:
    """Base repository for DynamoDB operations."""
    
    def __init__(self, dynamodb_resource, table_name: str):
        self.dynamodb = dynamodb_resource
        self.table_name = table_name
        self.table = dynamodb_resource.Table(table_name)
    
    async def get_item(self, key: Dict) -> Optional[Dict]:
        """Get single item by primary key."""
        try:
            response = self.table.get_item(Key=key)
            return response.get("Item")
        except ClientError as e:
            logger.error(f"DynamoDB get_item failed: {str(e)}")
            raise RepositoryError(f"Failed to get item: {str(e)}")
    
    async def put_item(self, item: Dict) -> Dict:
        """Create or replace item."""
        try:
            self.table.put_item(Item=item)
            return item
        except ClientError as e:
            logger.error(f"DynamoDB put_item failed: {str(e)}")
            raise RepositoryError(f"Failed to put item: {str(e)}")
    
    async def update_item(
        self,
        key: Dict,
        updates: Dict,
        condition: Optional[str] = None,
    ) -> Dict:
        """Update item attributes."""
        try:
            # Build update expression
            update_expr_parts = []
            expr_attr_names = {}
            expr_attr_values = {}
            
            for i, (attr, value) in enumerate(updates.items()):
                placeholder = f"#attr{i}"
                value_placeholder = f":val{i}"
                update_expr_parts.append(f"{placeholder} = {value_placeholder}")
                expr_attr_names[placeholder] = attr
                expr_attr_values[value_placeholder] = value
            
            update_expression = "SET " + ", ".join(update_expr_parts)
            
            kwargs = {
                "Key": key,
                "UpdateExpression": update_expression,
                "ExpressionAttributeNames": expr_attr_names,
                "ExpressionAttributeValues": expr_attr_values,
                "ReturnValues": "ALL_NEW",
            }
            
            if condition:
                kwargs["ConditionExpression"] = condition
            
            response = self.table.update_item(**kwargs)
            return response["Attributes"]
            
        except ClientError as e:
            logger.error(f"DynamoDB update_item failed: {str(e)}")
            raise RepositoryError(f"Failed to update item: {str(e)}")
    
    async def delete_item(self, key: Dict) -> bool:
        """Delete item by primary key."""
        try:
            self.table.delete_item(Key=key)
            return True
        except ClientError as e:
            logger.error(f"DynamoDB delete_item failed: {str(e)}")
            raise RepositoryError(f"Failed to delete item: {str(e)}")
    
    async def query(
        self,
        key_condition: Any,
        index_name: Optional[str] = None,
        filter_condition: Optional[Any] = None,
        limit: Optional[int] = None,
        scan_forward: bool = True,
    ) -> List[Dict]:
        """Query items by key condition."""
        try:
            kwargs = {
                "KeyConditionExpression": key_condition,
                "ScanIndexForward": scan_forward,
            }
            
            if index_name:
                kwargs["IndexName"] = index_name
            
            if filter_condition:
                kwargs["FilterExpression"] = filter_condition
            
            if limit:
                kwargs["Limit"] = limit
            
            response = self.table.query(**kwargs)
            items = response.get("Items", [])
            
            # Handle pagination if needed
            while "LastEvaluatedKey" in response and (limit is None or len(items) < limit):
                kwargs["ExclusiveStartKey"] = response["LastEvaluatedKey"]
                response = self.table.query(**kwargs)
                items.extend(response.get("Items", []))
            
            return items[:limit] if limit else items
            
        except ClientError as e:
            logger.error(f"DynamoDB query failed: {str(e)}")
            raise RepositoryError(f"Failed to query: {str(e)}")
```

**Acceptance Criteria**:
- ✅ Standard CRUD methods implemented
- ✅ Query method with pagination support
- ✅ Dynamic update expression builder
- ✅ Error handling with custom exceptions
- ✅ Logging for debugging

---

### 6.6.2 User Repository

**File**: `skill-search/backend/repositories/user_repository.py`

**Requirements**:
1. Extend base repository
2. User-specific methods (get by email, update skills, etc.)
3. GSI query method (query by skill ID)

**Implementation**:

```python
from typing import Dict, List, Optional
from boto3.dynamodb.conditions import Key
from repositories.dynamodb_repository import DynamoDBRepository
from utils.logger import setup_logger

logger = setup_logger(__name__)

class UserRepository(DynamoDBRepository):
    """Repository for Users table operations."""
    
    async def get_user(self, email: str) -> Optional[Dict]:
        """Get user by email (primary key)."""
        return await self.get_item({"email": email})
    
    async def create_user(self, user_data: Dict) -> Dict:
        """Create new user."""
        return await self.put_item(user_data)
    
    async def update_user(self, email: str, updates: Dict) -> Dict:
        """Update user attributes."""
        return await self.update_item({"email": email}, updates)
    
    async def delete_user(self, email: str) -> bool:
        """Delete user."""
        return await self.delete_item({"email": email})
    
    async def query_users_by_skill(
        self,
        skill_id: str,
        limit: int = 100
    ) -> List[Dict]:
        """Query users with specific skill (uses SkillIndex GSI)."""
        logger.info(f"Querying users with skill: {skill_id}")
        
        users = await self.query(
            key_condition=Key("skillId").eq(skill_id),
            index_name="SkillIndex",
            limit=limit,
        )
        
        logger.info(f"Found {len(users)} users with skill {skill_id}")
        return users
    
    async def list_all_users(self, limit: Optional[int] = None) -> List[Dict]:
        """List all users (scan operation - use sparingly)."""
        logger.warning("Performing table scan - should be avoided in production")
        try:
            response = self.table.scan(Limit=limit) if limit else self.table.scan()
            return response.get("Items", [])
        except Exception as e:
            logger.error(f"Failed to scan users table: {str(e)}")
            raise
```

**Acceptance Criteria**:
- ✅ Get user by email
- ✅ Create new user
- ✅ Update user attributes (generic method)
- ✅ Delete user
- ✅ Query users by skill ID using GSI
- ✅ List all users (scan - for admin purposes only)

---

---

### 6.6.3 Embeddings Jobs Repository

**File**: `skill-search/backend/repositories/embeddings_jobs_repository.py`

**Requirements**:
1. Extend base repository
2. Job-specific methods (create, update status, list recent)

**Implementation**:

```python
from typing import Dict, List
from repositories.dynamodb_repository import DynamoDBRepository
from boto3.dynamodb.conditions import Key
from utils.logger import setup_logger

logger = setup_logger(__name__)

class EmbeddingsJobsRepository(DynamoDBRepository):
    """Repository for EmbeddingsJobs table operations."""
    
    async def get_job(self, job_id: str) -> Dict:
        """Get job by ID."""
        return await self.get_item({"jobId": job_id})
    
    async def create_job(self, job_data: Dict) -> Dict:
        """Create new embeddings job record."""
        return await self.put_item(job_data)
    
    async def update_job(self, job_id: str, updates: Dict) -> Dict:
        """Update job status/metadata."""
        return await self.update_item({"jobId": job_id}, updates)
    
    async def list_jobs(self, limit: int = 10) -> List[Dict]:
        """List recent jobs (scan, ordered by startedAt)."""
        try:
            response = self.table.scan(Limit=limit)
            jobs = response.get("Items", [])
            
            # Sort by startedAt descending (most recent first)
            jobs.sort(key=lambda x: x.get("startedAt", ""), reverse=True)
            
            return jobs[:limit]
        except Exception as e:
            logger.error(f"Failed to list jobs: {str(e)}")
            raise
```

**Acceptance Criteria**:
- ✅ Get job by ID
- ✅ Create new job
- ✅ Update job status
- ✅ List recent jobs sorted by start time

**Note**: For Release 1, simple scan is acceptable. Future: Add GSI on status + startedAt for efficient queries.

---

### 6.6.4 S3 Repository

**File**: `skill-search/backend/repositories/s3_repository.py`

**Requirements**:
1. Get object from S3
2. Put object to S3
3. List objects by prefix
4. Handle versioning

**Implementation**:

```python
from typing import Dict, List, Optional
from botocore.exceptions import ClientError
from utils.logger import setup_logger
from utils.exceptions import RepositoryError

logger = setup_logger(__name__)

class S3Repository:
    """Repository for S3 data bucket operations."""
    
    def __init__(self, s3_client, bucket_name: str):
        self.s3_client = s3_client
        self.bucket_name = bucket_name
    
    async def get_object(self, key: str) -> str:
        """Get object content as string."""
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=key
            )
            content = response["Body"].read().decode("utf-8")
            
            logger.debug(f"Retrieved S3 object: s3://{self.bucket_name}/{key}")
            return content
            
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            if error_code == "NoSuchKey":
                logger.error(f"S3 object not found: {key}")
                raise RepositoryError(f"Object not found: {key}")
            else:
                logger.error(f"S3 get_object failed: {str(e)}")
                raise RepositoryError(f"Failed to get object: {str(e)}")
    
    async def put_object(
        self,
        key: str,
        content: str,
        content_type: str = "application/json"
    ) -> Dict:
        """Put object to S3."""
        try:
            response = self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=content.encode("utf-8"),
                ContentType=content_type,
            )
            
            logger.info(f"Saved S3 object: s3://{self.bucket_name}/{key}")
            return {
                "bucket": self.bucket_name,
                "key": key,
                "versionId": response.get("VersionId"),
                "etag": response.get("ETag"),
            }
            
        except ClientError as e:
            logger.error(f"S3 put_object failed: {str(e)}")
            raise RepositoryError(f"Failed to put object: {str(e)}")
    
    async def list_objects(self, prefix: str = "", max_keys: int = 1000) -> List[Dict]:
        """List objects by prefix."""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys,
            )
            
            objects = response.get("Contents", [])
            logger.debug(f"Listed {len(objects)} objects with prefix: {prefix}")
            
            return [
                {
                    "key": obj["Key"],
                    "size": obj["Size"],
                    "lastModified": obj["LastModified"].isoformat(),
                    "etag": obj["ETag"],
                }
                for obj in objects
            ]
            
        except ClientError as e:
            logger.error(f"S3 list_objects failed: {str(e)}")
            raise RepositoryError(f"Failed to list objects: {str(e)}")
    
    async def get_object_versions(self, key: str, max_versions: int = 10) -> List[Dict]:
        """Get version history for object."""
        try:
            response = self.s3_client.list_object_versions(
                Bucket=self.bucket_name,
                Prefix=key,
                MaxKeys=max_versions,
            )
            
            versions = response.get("Versions", [])
            logger.debug(f"Retrieved {len(versions)} versions for: {key}")
            
            return [
                {
                    "versionId": v["VersionId"],
                    "isLatest": v["IsLatest"],
                    "lastModified": v["LastModified"].isoformat(),
                    "size": v["Size"],
                }
                for v in versions
            ]
            
        except ClientError as e:
            logger.error(f"S3 list_object_versions failed: {str(e)}")
            raise RepositoryError(f"Failed to get versions: {str(e)}")
```

**Acceptance Criteria**:
- ✅ Get object content as string
- ✅ Put object with versioning
- ✅ List objects by prefix
- ✅ Get version history for object
- ✅ Error handling for not found and other errors

---

## 6.7 Utility Modules

### 6.7.1 TTL Cache

**File**: `skill-search/backend/utils/cache.py`

**Requirements**:
1. Generic in-memory cache with TTL
2. Thread-safe operations
3. Automatic expiration checking

**Implementation**:

```python
from typing import Any, Optional
from datetime import datetime, timedelta
from threading import Lock
from dataclasses import dataclass

@dataclass
class CacheEntry:
    """Cache entry with value and expiration."""
    value: Any
    expires_at: datetime

class TTLCache:
    """Thread-safe in-memory cache with time-to-live."""
    
    def __init__(self, ttl: int = 300):
        """
        Initialize cache.
        
        Args:
            ttl: Time-to-live in seconds (default: 5 minutes)
        """
        self.ttl = ttl
        self._cache: dict[str, CacheEntry] = {}
        self._lock = Lock()
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache if not expired."""
        with self._lock:
            entry = self._cache.get(key)
            
            if entry is None:
                return None
            
            # Check if expired
            if datetime.utcnow() > entry.expires_at:
                # Remove expired entry
                del self._cache[key]
                return None
            
            return entry.value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Set value in cache with TTL."""
        expires_at = datetime.utcnow() + timedelta(seconds=ttl or self.ttl)
        
        with self._lock:
            self._cache[key] = CacheEntry(value=value, expires_at=expires_at)
    
    def delete(self, key: str):
        """Delete key from cache."""
        with self._lock:
            self._cache.pop(key, None)
    
    def clear(self):
        """Clear all cache entries."""
        with self._lock:
            self._cache.clear()
    
    def cleanup_expired(self):
        """Remove all expired entries (for maintenance)."""
        now = datetime.utcnow()
        
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if now > entry.expires_at
            ]
            
            for key in expired_keys:
                del self._cache[key]
            
            return len(expired_keys)
```

**Acceptance Criteria**:
- ✅ Thread-safe get/set/delete operations
- ✅ Automatic expiration on get
- ✅ Configurable TTL per cache instance
- ✅ Override TTL per set operation
- ✅ Cleanup method for expired entries

---

### 6.7.2 Logger Setup

**File**: `skill-search/backend/utils/logger.py`

**Requirements**:
1. Structured logging for CloudWatch
2. JSON format for log parsing
3. Include timestamp, level, message, context

**Implementation**:

```python
import logging
import sys
from pythonjsonlogger import jsonlogger
from config import get_settings

settings = get_settings()

def setup_logger(name: str) -> logging.Logger:
    """
    Setup structured logger for CloudWatch.
    
    Args:
        name: Logger name (usually __name__)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    logger.setLevel(settings.LOG_LEVEL)
    
    # Console handler with JSON formatter
    handler = logging.StreamHandler(sys.stdout)
    
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S"
    )
    
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    # Don't propagate to root logger
    logger.propagate = False
    
    return logger
```

**Dependencies** (add to `requirements.txt`):
```
python-json-logger==2.0.7
```

**Acceptance Criteria**:
- ✅ JSON-formatted logs for CloudWatch parsing
- ✅ Includes timestamp, level, logger name, message
- ✅ Configurable log level from environment
- ✅ Avoids duplicate handlers

---

### 6.7.3 Custom Exceptions

**File**: `skill-search/backend/utils/exceptions.py`

**Requirements**:
1. Define custom exception classes
2. HTTP status code mapping
3. Error response formatting

**Implementation**:

```python
from fastapi import HTTPException, status

class SkillsAppException(Exception):
    """Base exception for Skills App."""
    pass

class RepositoryError(SkillsAppException):
    """Database/storage operation failed."""
    pass

class SkillsNotFoundError(SkillsAppException):
    """Skills master not found."""
    pass

class UserNotFoundError(SkillsAppException):
    """User not found."""
    
    def __init__(self, email: str):
        self.email = email
        super().__init__(f"User not found: {email}")

class UnauthorizedError(SkillsAppException):
    """Authentication failed."""
    pass

class ForbiddenError(SkillsAppException):
    """Authorization failed."""
    pass

# FastAPI HTTP exception helpers
def http_404(detail: str) -> HTTPException:
    """Create 404 Not Found exception."""
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

def http_400(detail: str) -> HTTPException:
    """Create 400 Bad Request exception."""
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

def http_401(detail: str) -> HTTPException:
    """Create 401 Unauthorized exception."""
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)

def http_403(detail: str) -> HTTPException:
    """Create 403 Forbidden exception."""
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)

def http_500(detail: str) -> HTTPException:
    """Create 500 Internal Server Error exception."""
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
```

**Acceptance Criteria**:
- ✅ Custom exception hierarchy
- ✅ HTTP exception helpers for consistent error responses
- ✅ User-friendly error messages

---

## 6.8 Background Workers

### 6.8.1 Embeddings Worker

**File**: `skill-search/backend/workers/embeddings_worker.py`

**Requirements**:
1. Run as standalone ECS task (separate from API service)
2. Accept JOB_ID environment variable
3. Generate embeddings for all users
4. Update job status in DynamoDB
5. Save embeddings to S3 and Vector Index

**Implementation Structure**:

```python
#!/usr/bin/env python3
"""
Embeddings generation worker.

Runs as ECS Fargate task triggered by admin API.
Reads JOB_ID from environment, generates embeddings for all users,
and updates job status in DynamoDB.
"""

import os
import sys
import asyncio
import boto3
from datetime import datetime
from typing import List, Dict
from repositories.user_repository import UserRepository
from repositories.embeddings_jobs_repository import EmbeddingsJobsRepository
from repositories.s3_repository import S3Repository
from utils.logger import setup_logger
from config import get_settings

logger = setup_logger(__name__)
settings = get_settings()

async def generate_embeddings(users: List[Dict]) -> List[Dict]:
    """
    Generate embeddings for user profiles.
    
    Uses existing logic from skill-embeddings/scripts/skill-embeddings.py
    """
    # TODO: Port logic from existing embeddings script
    # 1. Extract skill IDs from each user
    # 2. Call Bedrock Titan Embeddings model
    # 3. Return list of embeddings with metadata
    pass

async def save_embeddings_to_s3(embeddings: List[Dict], s3_repo: S3Repository) -> str:
    """Save embeddings JSONL to data bucket."""
    # Generate filename with timestamp
    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    key = f"embeddings/skill-embeddings-{timestamp}.jsonl"
    
    # Convert to JSONL format
    import json
    jsonl_content = "\n".join(json.dumps(e) for e in embeddings)
    
    # Save to S3
    result = await s3_repo.put_object(key, jsonl_content, content_type="application/jsonl")
    
    logger.info(f"Saved embeddings to S3: {key}")
    return key

async def update_vector_index(embeddings: List[Dict], vector_bucket: str):
    """
    Update S3 Vector Index.
    
    Uses existing logic from skill-embeddings script.
    """
    # TODO: Port logic for vector index update
    pass

async def main():
    """Main worker execution."""
    # Get job ID from environment
    job_id = os.environ.get("JOB_ID")
    if not job_id:
        logger.error("JOB_ID environment variable not set")
        sys.exit(1)
    
    logger.info(f"Starting embeddings generation for job: {job_id}")
    
    # Initialize repositories
    dynamodb = boto3.resource("dynamodb", region_name=settings.AWS_REGION)
    s3_client = boto3.client("s3", region_name=settings.AWS_REGION)
    
    user_repo = UserRepository(dynamodb, settings.USERS_TABLE)
    jobs_repo = EmbeddingsJobsRepository(dynamodb, settings.EMBEDDINGS_JOBS_TABLE)
    s3_repo = S3Repository(s3_client, settings.DATA_BUCKET)
    
    try:
        # Update job status to RUNNING
        await jobs_repo.update_job(job_id, {"status": "RUNNING"})
        
        # 1. Fetch all users
        logger.info("Fetching all users...")
        users = await user_repo.list_all_users()
        logger.info(f"Found {len(users)} users")
        
        # 2. Generate embeddings
        logger.info("Generating embeddings...")
        embeddings = await generate_embeddings(users)
        logger.info(f"Generated {len(embeddings)} embeddings")
        
        # 3. Save embeddings to S3
        logger.info("Saving embeddings to S3...")
        embeddings_key = await save_embeddings_to_s3(embeddings, s3_repo)
        
        # 4. Update vector index
        logger.info("Updating vector index...")
        await update_vector_index(embeddings, settings.VECTOR_BUCKET)
        
        # 5. Mark job as completed
        await jobs_repo.update_job(job_id, {
            "status": "COMPLETED",
            "completedAt": datetime.utcnow().isoformat(),
            "embeddingsFileKey": embeddings_key,
            "totalEmbeddings": len(embeddings),
        })
        
        logger.info(f"Job completed successfully: {job_id}")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"Job failed: {str(e)}", exc_info=True)
        
        # Mark job as failed
        await jobs_repo.update_job(job_id, {
            "status": "FAILED",
            "completedAt": datetime.utcnow().isoformat(),
            "error": str(e),
        })
        
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
```

**Acceptance Criteria**:
- ✅ Reads JOB_ID from environment variable
- ✅ Updates job status throughout execution
- ✅ Fetches all users from DynamoDB
- ✅ Generates embeddings using Bedrock (reuse existing logic)
- ✅ Saves embeddings JSONL to S3 data bucket
- ✅ Updates S3 Vector Index (reuse existing logic)
- ✅ Marks job as COMPLETED or FAILED
- ✅ Exits with appropriate exit code

**Integration Points**:
- Triggered by `EmbeddingsService.trigger_embeddings_generation()`
- Runs independently as ECS task
- Updates shared DynamoDB table for status tracking

---

## 6.9 Testing

### 6.9.1 Unit Tests

**File**: `skill-search/backend/tests/test_skills_service.py`

**Test Cases**:
1. Test cache initialization
2. Test skills master loading from S3
3. Test cache hit/miss behavior
4. Test cache TTL expiration
5. Test force refresh
6. Test flattening algorithm

**Example Structure**:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock
from services.skills_service import SkillsService
from repositories.s3_repository import S3Repository

@pytest.fixture
def mock_s3_repo():
    """Mock S3 repository."""
    repo = MagicMock(spec=S3Repository)
    repo.get_object = AsyncMock()
    return repo

@pytest.fixture
def skills_service(mock_s3_repo):
    """Create SkillsService with mocked dependencies."""
    return SkillsService(mock_s3_repo, cache_ttl=5)

@pytest.mark.asyncio
async def test_get_skills_loads_from_s3(skills_service, mock_s3_repo):
    """Test that get_skills loads from S3 on first call."""
    mock_s3_repo.get_object.return_value = '{"category": {"name": "Test"}}'
    
    result = await skills_service.get_skills()
    
    assert result == {"category": {"name": "Test"}}
    mock_s3_repo.get_object.assert_called_once_with("skills/skills-master.json")

@pytest.mark.asyncio
async def test_get_skills_uses_cache_on_second_call(skills_service, mock_s3_repo):
    """Test that get_skills uses cache on subsequent calls."""
    mock_s3_repo.get_object.return_value = '{"category": {"name": "Test"}}'
    
    # First call
    await skills_service.get_skills()
    
    # Second call
    result = await skills_service.get_skills()
    
    # S3 should only be called once
    assert mock_s3_repo.get_object.call_count == 1
    assert result == {"category": {"name": "Test"}}

# ... more tests
```

**Acceptance Criteria**:
- ✅ Tests for all public methods
- ✅ Tests for cache behavior
- ✅ Tests for error handling
- ✅ Use mocks for external dependencies (S3, DynamoDB)

---

### 6.9.2 Integration Tests

**File**: `skill-search/backend/tests/test_search_integration.py`

**Test Cases**:
1. End-to-end search flow
2. Authentication integration
3. DynamoDB query integration
4. S3 data loading integration

**Example Structure**:

```python
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

@pytest.mark.integration
def test_search_endpoint_requires_auth():
    """Test that search endpoint requires authentication."""
    response = client.post("/api/search", json={
        "requiredSkills": ["skill1"],
        "niceToHaveSkills": []
    })
    
    assert response.status_code == 401

@pytest.mark.integration
def test_search_endpoint_with_valid_token():
    """Test search with valid JWT token."""
    # TODO: Generate test JWT token
    token = "test_token"
    
    response = client.post(
        "/api/search",
        json={
            "requiredSkills": ["skill1"],
            "niceToHaveSkills": []
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code in [200, 401]  # Depends on token validity
```

**Acceptance Criteria**:
- ✅ Tests cover main user flows
- ✅ Tests use real AWS services (LocalStack or dev environment)
- ✅ Tests validate authentication/authorization
- ✅ Tests validate data persistence

---

## 6.10 Deployment

### 6.10.1 Dockerfile

**File**: `skill-search/backend/Dockerfile`

**Requirements**:
1. Multi-stage build for smaller image
2. Python 3.11+ base image
3. Install dependencies
4. Copy application code
5. Run as non-root user

**Implementation**:

```dockerfile
# Build stage
FROM python:3.11-slim AS builder

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Runtime stage
FROM python:3.11-slim

WORKDIR /app

# Copy dependencies from builder
COPY --from=builder /root/.local /root/.local

# Copy application code
COPY . .

# Make sure scripts in .local are usable
ENV PATH=/root/.local/bin:$PATH

# Create non-root user
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Acceptance Criteria**:
- ✅ Multi-stage build reduces image size
- ✅ Runs as non-root user
- ✅ Dependencies cached in separate layer
- ✅ Exposes port 8000
- ✅ Uses Uvicorn as ASGI server

---

### 6.10.2 Docker Build & Push

**Build Command**:
```bash
# Build for local testing
docker build -t skills-app-backend:latest skill-search/backend/

# Build for specific environment
docker build \
  --build-arg ENVIRONMENT=dev \
  -t skills-app-backend:dev \
  skill-search/backend/
```

**Push to ECR** (automated via GitHub Actions):
```bash
# Authenticate Docker to ECR
aws ecr get-login-password --region ap-southeast-2 | \
  docker login --username AWS --password-stdin {account}.dkr.ecr.ap-southeast-2.amazonaws.com

# Tag image
docker tag skills-app-backend:latest \
  {account}.dkr.ecr.ap-southeast-2.amazonaws.com/skills-app-backend-dev:latest

# Push image
docker push {account}.dkr.ecr.ap-southeast-2.amazonaws.com/skills-app-backend-dev:latest
```

---

[← Back to Infrastructure Specifications](./05-infrastructure-specifications.md) | [Next: Frontend Application Implementation →](./07-frontend-application-implementation.md)
