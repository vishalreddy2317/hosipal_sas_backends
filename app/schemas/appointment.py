# app/schemas/appointment.py (INTEGRATED VERSION)
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from decimal import Decimal
from app.core.enums import AppointmentStatus

class AppointmentBase(BaseModel):
    patient_id: int
    doctor_user_id: int = Field(..., description="User ID of the doctor")
    department_id: Optional[int] = None
    appointment_date: datetime
    start_time: datetime
    end_time: datetime
    reason: Optional[str] = None

    @validator('end_time')
    def validate_end_time(cls, v, values):
        if 'start_time' in values and v <= values['start_time']:
            raise ValueError('end_time must be after start_time')
        return v
    
    @validator('start_time')
    def validate_future_appointment(cls, v):
        if v < datetime.now():
            raise ValueError('Appointment must be in the future')
        return v

class AppointmentCreate(AppointmentBase):
    pass

class AppointmentUpdate(BaseModel):
    appointment_date: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    status: Optional[AppointmentStatus] = None
    notes: Optional[str] = None

class AppointmentResponse(AppointmentBase):
    id: int
    appointment_id: str
    tenant_id: int
    status: AppointmentStatus
    consultation_fee: Optional[Decimal]
    notes: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    cancellation_reason: Optional[str]
    
    # Nested relationships (optional)
    patient: Optional[dict] = None
    doctor: Optional[dict] = None
    
    class Config:
        from_attributes = True

class AppointmentCancel(BaseModel):
    cancellation_reason: str = Field(..., min_length=5, description="Reason for cancellation")