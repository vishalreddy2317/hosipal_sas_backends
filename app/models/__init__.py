# app/models/__init__.py (COMPLETE INTEGRATED VERSION)

# Authentication & User Management
from app.models.user import User, UserSession, UserRole, UserDevice
from app.models.hospital import Hospital
from app.models.department import Department
from app.models.tenant import Tenant
from app.models.two_factor import TwoFactorBackupCode, TwoFactorOTP

# Appointment System
from app.models.patient_master import PatientMaster
from app.models.appointment import Appointment
from app.models.payment import Payment
from app.models.reminder import Reminder

__all__ = [
    # Auth System
    "User",
    "UserSession",
    "UserRole",
    "UserDevice",
    "Hospital",
    "Department",
    "Tenant",
    "TwoFactorBackupCode",
    "TwoFactorOTP",
    
    # Appointment System
    "PatientMaster",
    "Appointment",
    "Payment",
    "Reminder"
]