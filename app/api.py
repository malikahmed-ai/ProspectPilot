import logging
import os
import json

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Request,
    status,
)
from contextlib import asynccontextmanager
from uuid import uuid4
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import text, func
from pydantic import BaseModel, HttpUrl, Field, EmailStr
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.agent import analyze_business
from app.database.connection import get_db, engine
from app.database.models import (
    User,
    Plan,
    CreditTransaction,
)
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
    DUMMY_PASSWORD_HASH,
)
from app.routes.billing import router as billing_router
from app.services.rate_limit import limiter
from app.services.credits import (
    consume_credits,
    add_credits,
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
    logger.info("ProspectPilot API starting...")
    yield
    logger.info("ProspectPilot API shutting down.")

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
IS_PRODUCTION = APP_ENV == "production"

raw_cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
cors_origins = [
    origin.strip().rstrip("/")
    for origin in raw_cors_origins.split(",")
    if origin.strip()
]

raw_allowed_hosts = os.getenv(
    "ALLOWED_HOSTS",
    "localhost,127.0.0.1,testserver",
)
allowed_hosts = [
    host.strip().lower()
    for host in raw_allowed_hosts.split(",")
    if host.strip()
]

rate_limit_storage_uri = os.getenv(
    "RATE_LIMIT_STORAGE_URI",
    "memory://",
).strip()

if IS_PRODUCTION:
    if not cors_origins or "*" in cors_origins:
        raise RuntimeError("Production CORS_ORIGINS must contain explicit origins.")
    if any(not origin.startswith("https://") for origin in cors_origins):
        raise RuntimeError("Production CORS origins must use HTTPS.")
    if (
        not allowed_hosts
        or "*" in allowed_hosts
        or set(allowed_hosts).issubset({"localhost", "127.0.0.1", "testserver"})
    ):
        raise RuntimeError("Production ALLOWED_HOSTS must contain the real API hostname.")
    if rate_limit_storage_uri.startswith("memory://"):
        raise RuntimeError(
            "Production requires shared RATE_LIMIT_STORAGE_URI (Redis recommended)."
        )

app = FastAPI(
    title="ProspectPilot API",
    description="AI-powered business research and sales prospecting API",
    version="2.1.0",
    lifespan=lifespan,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

app.include_router(billing_router)

app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=allowed_hosts,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
    max_age=600,
)

class RequestBodyLimitMiddleware:
    """Bound request bodies before FastAPI/Pydantic reads them."""

    def __init__(self, app, max_bytes: int = 1_048_576):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") not in {"POST", "PUT", "PATCH"}:
            await self.app(scope, receive, send)
            return

        content_length = None
        for key, value in scope.get("headers", []):
            if key.lower() == b"content-length":
                try:
                    content_length = int(value.decode("ascii"))
                except (ValueError, UnicodeDecodeError):
                    content_length = self.max_bytes + 1
                break

        if content_length is not None and content_length > self.max_bytes:
            await self._reject(send)
            return

        body = bytearray()
        more_body = True
        while more_body:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > self.max_bytes:
                await self._reject(send)
                return
            more_body = message.get("more_body", False)

        delivered = False

        async def replay_receive():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return {"type": "http.disconnect"}

        await self.app(scope, replay_receive, send)

    @staticmethod
    async def _reject(send):
        payload = json.dumps({"detail": "Request body too large."}).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 413,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(payload)).encode("ascii")),
            ],
        })
        await send({"type": "http.response.body", "body": payload})

app.add_middleware(RequestBodyLimitMiddleware, max_bytes=1_048_576)

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    request_id = uuid4().hex
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "no-store"
    if IS_PRODUCTION:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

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
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Health check database probe failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service temporarily unavailable.",
        )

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

    # Find the active Starter plan.
    starter_plan = db.query(Plan).filter(
        Plan.slug == "starter",
        Plan.is_active.is_(True),
    ).first()

    if not starter_plan or starter_plan.credits <= 0:
        logger.error("Active Starter plan is missing or invalid.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Registration is temporarily unavailable.",
        )

    user = User(
        email=email,
        password_hash=hash_password(auth_data.password),
    )

    try:
        db.add(user)
        db.flush()

        # Grant Starter plan credits to the new user.
        # Balance starts at 0, so balance_after = starter credits.
        starter_credit = CreditTransaction(
            user_id=user.id,
            transaction_type="signup_bonus",
            credit_delta=starter_plan.credits,
            balance_after=starter_plan.credits,
            reference_key=f"signup-{uuid4().hex}",
            description=f"Starter plan credits: {starter_plan.name}",
        )
        db.add(starter_credit)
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

    logger.info(
        "New account registered: %s with %s starter credits",
        user.id,
        starter_plan.credits,
    )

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

    if user is None:
        # Perform a real hash verification for unknown accounts too.
        verify_password(auth_data.password, DUMMY_PASSWORD_HASH)
        valid_password = False
    else:
        valid_password = verify_password(
            auth_data.password,
            user.password_hash,
        )

    if not valid_password:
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

    research_reference = f"research-{uuid4().hex}"

    try:
        consume_credits(
            db=db,
            user_id=user.id,
            amount=1,
            description=f"Research for {business_name}",
            reference_key=research_reference,
        )
    except ValueError as exc:
        if "Insufficient credits" in str(exc):
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail="Not enough credits. Please top up your credits.",
            )
        logger.warning("Credit transaction rejected for user %s", user.id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not process the credit transaction.",
        )
    except Exception:
        logger.exception("Credit deduction failed for user %s", user.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not deduct credits. Please try again.",
        )

    logger.info(
        "User %s started research for %s (1 credit consumed)",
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
                detail="Business analysis could not be completed.",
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

    except HTTPException as exc:
        # The only expected HTTPException inside this block is a failed
        # business analysis. Refund is tied to the exact usage ledger entry.
        try:
            add_credits(
                db=db,
                user_id=user.id,
                amount=1,
                transaction_type="refund",
                description=f"Refund for failed research: {business_name}",
                reference_key=f"{research_reference}-refund",
                related_reference_key=research_reference,
            )
        except Exception:
            logger.exception("Credit refund failed for user %s", user.id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=(
                    "Business research failed and the credit refund could not be confirmed. "
                    "Please contact support before retrying."
                ),
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Business analysis could not be completed.",
        ) from exc

    except Exception as exc:
        refund_succeeded = False
        try:
            add_credits(
                db=db,
                user_id=user.id,
                amount=1,
                transaction_type="refund",
                description=f"Refund for failed research: {business_name}",
                reference_key=f"{research_reference}-refund",
                related_reference_key=research_reference,
            )
            refund_succeeded = True
        except Exception:
            logger.exception("Credit refund failed for user %s", user.id)

        logger.exception("Analysis failed for user %s", user.id)
        public_message = (
            "Business research failed. Your credit has been refunded. Please try again."
            if refund_succeeded
            else "Business research failed and the credit refund could not be confirmed. "
                 "Please contact support before retrying."
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=public_message,
        ) from exc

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