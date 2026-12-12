import logging
import os

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Request,
    status,
)
from contextlib import asynccontextmanager
from app.database.init_db import initialize_database
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl, Field, EmailStr
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.agent import analyze_business
from app.database.connection import get_db
from app.database.models import User
from app.database.repository import (
    save_report,
    get_all_reports,
    get_report_by_id,
    delete_report_by_id,
)
from app.services.security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)

# =========================================================
# LOGGING
# =========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
)

logger = logging.getLogger(__name__)

# =========================================================
# APPLICATION
# =========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing ProspectPilot database...")
    initialize_database()
    logger.info("Database initialization completed.")
    yield
    logger.info("ProspectPilot API shutting down.")

app = FastAPI(
    title="ProspectPilot API",
    description="AI-powered business research and sales prospecting API",
    version="2.1.0",
    lifespan=lifespan,
)

limiter = Limiter(key_func=get_remote_address)

app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)

# =========================================================
# CORS
# =========================================================
# Development default:
#   http://localhost:5173,http://127.0.0.1:5173
#
# Production .env example:
#   CORS_ORIGINS=https://your-real-frontend-domain.com
#
# Bearer-token authentication is used, not cookies, so
# allow_credentials remains False.

raw_cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)

cors_origins = [
    origin.strip().rstrip("/")
    for origin in raw_cors_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# =========================================================
# REQUEST SCHEMAS
# =========================================================

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class BusinessRequest(BaseModel):
    business_name: str = Field(min_length=2, max_length=150)
    website: HttpUrl
    description: str = Field(min_length=5, max_length=2000)

# =========================================================
# RESPONSE HELPERS
# =========================================================

def serialize_report(report):
    return {
        "id": report.id,
        "business_name": report.business_name,
        "website": report.website,
        "description": report.business_description,
        "business_summary": report.business_summary,
        "findings": report.findings,
        "lead_score": report.lead_score,
        "outreach": report.outreach,
        "pages_researched": report.pages_researched,
        "created_at": (
            report.created_at.isoformat()
            if report.created_at
            else None
        ),
    }

def serialize_user(user: User):
    return {
        "id": user.id,
        "email": user.email,
    }

# =========================================================
# ROOT
# =========================================================

@app.get("/")
def home():
    return {
        "success": True,
        "message": "ProspectPilot API is running",
        "version": "2.1.0",
    }

# =========================================================
# HEALTH
# =========================================================

@app.get("/health")
def health_check():
    return {
        "success": True,
        "status": "healthy",
        "service": "ProspectPilot API",
    }

# =========================================================
# REGISTER
# =========================================================

@app.post("/auth/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("3/hour")
def register(
    request: Request,
    auth_data: RegisterRequest,
    db: Session = Depends(get_db),
):
    email = str(auth_data.email).strip().lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=email,
        password_hash=hash_password(auth_data.password),
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    except Exception:
        db.rollback()
        logger.exception("Account registration failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Account registration failed.",
        )

    logger.info("New account registered: %s", user.id)

    return {
        "success": True,
        "message": "Account created successfully.",
        "user": serialize_user(user),
    }

# =========================================================
# LOGIN
# =========================================================

@app.post("/auth/login")
@limiter.limit("5/minute")
def login(
    request: Request,
    auth_data: LoginRequest,
    db: Session = Depends(get_db),
):
    email = str(auth_data.email).strip().lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if user is None or not verify_password(
        auth_data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    token = create_access_token(user.id)

    return {
        "success": True,
        "access_token": token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": serialize_user(user),
    }

# =========================================================
# CURRENT USER
# =========================================================

@app.get("/auth/me")
def current_user(
    user: User = Depends(get_current_user),
):
    return {
        "success": True,
        "user": serialize_user(user),
    }

# =========================================================
# BUSINESS ANALYSIS
# =========================================================

@app.post("/analyze")
@limiter.limit("5/minute")
def analyze(
    request: Request,
    business_request: BusinessRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business_name = business_request.business_name.strip()
    description = business_request.description.strip()
    website = str(business_request.website)

    if not business_name or not description:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Business name and description are required.",
        )

    logger.info(
        "User %s started research for %s",
        user.id,
        business_name,
    )

    try:
        result = analyze_business(
            business_name=business_name,
            website=website,
            description=description,
        )

        if not isinstance(result, dict):
            raise RuntimeError("Invalid analysis response.")

        if result.get("success") is False:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=result.get(
                    "error",
                    "Business analysis could not be completed.",
                ),
            )

        saved_report = save_report(
            db=db,
            report_data=result,
            user_id=user.id,
        )

        result["report_id"] = saved_report.id

        logger.info(
            "Report %s saved for user %s",
            saved_report.id,
            user.id,
        )

        return result

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Analysis failed for user %s",
            user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Business research failed. Please try again.",
        )

# =========================================================
# GET USER REPORTS
# =========================================================

@app.get("/reports")
@limiter.limit("30/minute")
def list_reports(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        reports = get_all_reports(
            db=db,
            user_id=user.id,
        )

        return {
            "success": True,
            "total": len(reports),
            "reports": [
                serialize_report(report)
                for report in reports
            ],
        }

    except Exception:
        logger.exception(
            "Report retrieval failed for user %s",
            user.id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve saved reports.",
        )

# =========================================================
# GET ONE USER REPORT
# =========================================================

@app.get("/reports/{report_id}")
@limiter.limit("30/minute")
def retrieve_report(
    request: Request,
    report_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = get_report_by_id(
        db=db,
        report_id=report_id,
        user_id=user.id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research report not found.",
        )

    return {
        "success": True,
        "report": serialize_report(report),
    }

# =========================================================
# DELETE ONE USER REPORT
# =========================================================

@app.delete("/reports/{report_id}")
@limiter.limit("10/minute")
def delete_report(
    request: Request,
    report_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        deleted = delete_report_by_id(
            db=db,
            report_id=report_id,
            user_id=user.id,
        )

        # Same response for a missing report and another user's
        # report. This avoids revealing whether another account's
        # report ID exists.
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Research report not found.",
            )

        logger.info(
            "Report %s deleted by owner user %s",
            report_id,
            user.id,
        )

        return {
            "success": True,
            "message": "Research report deleted successfully.",
            "report_id": report_id,
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Report deletion failed for user %s",
            user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete research report.",
        )