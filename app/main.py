# app/main.py (INTEGRATED VERSION - Complete Hospital SaaS with Appointments)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import uvicorn
import logging

from app.core.config import settings
from app.database import Base, engine

# Import all routers from auth system
from app.api.v1.endpoints import auth, users, tenants, sessions, two_factor

# Import appointment routers
from app.api.v1.endpoints import appointments, patients

# Import tenant middleware
from app.middleware.tenant import TenantMiddleware

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    description="""
    🏥 Multi-Tenant Hospital Management System
    
    ## Features:
    - ✅ Multi-tenant architecture with complete data isolation
    - ✅ Two-factor authentication (2FA)
    - ✅ Advanced session management
    - ✅ Role-based access control (RBAC)
    - ✅ Appointment scheduling & management
    - ✅ Patient registration & records
    - ✅ Doctor management
    - ✅ Department management
    
    ## Authentication:
    All endpoints (except login/register) require Bearer token authentication
    Include header: `Authorization: Bearer <your_token>`
    Include header: `X-Tenant-ID: <tenant_id>` or `X-Tenant-Slug: <tenant_slug>`
    """
)

# ⭐ Add Tenant Middleware (BEFORE CORS)
app.add_middleware(TenantMiddleware)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Tenant-ID", "X-Tenant-Slug"]
)

# ==================== AUTHENTICATION & USER MANAGEMENT ====================

app.include_router(
    auth.router,
    prefix=f"{settings.API_V1_STR}/auth",
    tags=["🔐 Authentication"]
)

app.include_router(
    users.router,
    prefix=f"{settings.API_V1_STR}/users",
    tags=["👥 Users"]
)

app.include_router(
    tenants.router,
    prefix=f"{settings.API_V1_STR}/tenants",
    tags=["🏢 Tenants"]
)

app.include_router(
    sessions.router,
    prefix=f"{settings.API_V1_STR}/sessions",
    tags=["📱 Sessions"]
)

app.include_router(
    two_factor.router,
    prefix=f"{settings.API_V1_STR}/2fa",
    tags=["🔒 Two-Factor Auth"]
)

# ==================== APPOINTMENT MANAGEMENT ====================

app.include_router(
    appointments.router,
    prefix=f"{settings.API_V1_STR}/appointments",
    tags=["📅 Appointments"]
)

app.include_router(
    patients.router,
    prefix=f"{settings.API_V1_STR}/patients",
    tags=["🩺 Patients"]
)

# ==================== ROOT & HEALTH ENDPOINTS ====================

@app.get("/")
async def root():
    """API Root - Service Information"""
    return {
        "service": "Hospital Management System API",
        "version": settings.VERSION,
        "status": "running",
        "features": [
            "Multi-Tenant Architecture",
            "Two-Factor Authentication",
            "Advanced Session Management",
            "Role-Based Access Control",
            "Appointment Scheduling",
            "Patient Management",
            "Doctor Management"
        ],
        "documentation": {
            "swagger": "/docs",
            "redoc": "/redoc"
        },
        "tenant_identification": {
            "methods": [
                "X-Tenant-ID header",
                "X-Tenant-Slug header",
                "Subdomain (tenant.yourdomain.com)",
                "Custom domain"
            ]
        }
    }

@app.get("/health")
async def health_check():
    """Health Check Endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "hospital-management-api",
        "version": settings.VERSION
    }

@app.get(f"{settings.API_V1_STR}/info")
async def api_info():
    """API Information"""
    return {
        "api_version": "v1",
        "endpoints": {
            "authentication": f"{settings.API_V1_STR}/auth",
            "users": f"{settings.API_V1_STR}/users",
            "tenants": f"{settings.API_V1_STR}/tenants",
            "sessions": f"{settings.API_V1_STR}/sessions",
            "2fa": f"{settings.API_V1_STR}/2fa",
            "appointments": f"{settings.API_V1_STR}/appointments",
            "patients": f"{settings.API_V1_STR}/patients"
        },
        "roles": [
            "SUPERADMIN",
            "HOSPITAL_ADMIN",
            "DOCTOR",
            "NURSE",
            "LAB_ASSISTANT",
            "RECEPTIONIST",
            "PATIENT"
        ]
    }

# ==================== STARTUP & SHUTDOWN EVENTS ====================

@app.on_event("startup")
async def startup():
    """Initialize database tables on startup"""
    try:
        # Import all models to ensure they're registered
        from app.models import (
            User, UserSession, UserDevice, UserRole,
            Hospital, Department, Tenant,
            TwoFactorBackupCode, TwoFactorOTP,
            PatientMaster, Appointment, Payment, Reminder
        )
        
        async with engine.begin() as conn:
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("✅ Database tables created successfully")
        logger.info(f"🚀 {settings.PROJECT_NAME} v{settings.VERSION} started")
        logger.info(f"📚 Documentation available at /docs")
        
    except Exception as e:
        logger.error(f"❌ Error creating database tables: {e}")
        raise

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    await engine.dispose()
    logger.info("🛑 Application shutdown - Database connections closed")

# ==================== ERROR HANDLERS ====================

from fastapi import Request
from fastapi.responses import JSONResponse
from app.core.exceptions import (
    SlotConflictException,
    NotFoundException,
    InvalidTimeSlotException,
    DoctorNotAvailableException
)

@app.exception_handler(SlotConflictException)
async def slot_conflict_exception_handler(request: Request, exc: SlotConflictException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(NotFoundException)
async def not_found_exception_handler(request: Request, exc: NotFoundException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(InvalidTimeSlotException)
async def invalid_timeslot_exception_handler(request: Request, exc: InvalidTimeSlotException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(DoctorNotAvailableException)
async def doctor_not_available_exception_handler(request: Request, exc: DoctorNotAvailableException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

# ==================== RUN APPLICATION ====================

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )