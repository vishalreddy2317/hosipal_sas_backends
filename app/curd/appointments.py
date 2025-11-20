# app/crud/appointments.py (INTEGRATED VERSION with Tenant Isolation)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from app.models.appointment import Appointment
from app.models.user import User, UserRole
from app.models.patient_master import PatientMaster
from app.core.exceptions import SlotConflictException, NotFoundException
from app.core.enums import AppointmentStatus
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate
import uuid
from datetime import datetime
from typing import List, Optional

async def check_slot_availability(
    db: AsyncSession,
    doctor_user_id: int,
    start_time: datetime,
    end_time: datetime,
    tenant_id: int,
    exclude_appointment_id: Optional[int] = None
) -> bool:
    """Check if a time slot is available for a doctor (tenant-isolated)"""
    query = select(Appointment).where(
        Appointment.tenant_id == tenant_id,
        Appointment.doctor_user_id == doctor_user_id,
        Appointment.status.in_([
            AppointmentStatus.SCHEDULED,
            AppointmentStatus.CONFIRMED,
            AppointmentStatus.IN_PROGRESS
        ]),
        or_(
            and_(
                Appointment.start_time <= start_time,
                Appointment.end_time > start_time
            ),
            and_(
                Appointment.start_time < end_time,
                Appointment.end_time >= end_time
            ),
            and_(
                Appointment.start_time >= start_time,
                Appointment.end_time <= end_time
            )
        )
    )
    
    if exclude_appointment_id:
        query = query.where(Appointment.id != exclude_appointment_id)
    
    result = await db.execute(query)
    existing = result.scalars().first()
    
    return existing is None

async def create_appointment(
    db: AsyncSession,
    appointment_data: AppointmentCreate,
    tenant_id: int,
    created_by_user_id: int
) -> Appointment:
    """Create a new appointment with conflict checking and tenant isolation"""
    
    # Verify doctor belongs to tenant
    doctor_query = select(User).where(
        User.id == appointment_data.doctor_user_id,
        User.tenant_id == tenant_id,
        User.role == UserRole.DOCTOR,
        User.is_active == True
    )
    doctor_result = await db.execute(doctor_query)
    doctor = doctor_result.scalar_one_or_none()
    
    if not doctor:
        raise NotFoundException("Doctor not found or not available in this tenant")
    
    # Verify patient belongs to tenant
    patient_query = select(PatientMaster).where(
        PatientMaster.id == appointment_data.patient_id,
        PatientMaster.tenant_id == tenant_id,
        PatientMaster.is_active == 1
    )
    patient_result = await db.execute(patient_query)
    patient = patient_result.scalar_one_or_none()
    
    if not patient:
        raise NotFoundException("Patient not found or not available in this tenant")
    
    # Check if slot is available
    is_available = await check_slot_availability(
        db,
        appointment_data.doctor_user_id,
        appointment_data.start_time,
        appointment_data.end_time,
        tenant_id
    )
    
    if not is_available:
        raise SlotConflictException("This time slot is already booked")
    
    # Generate unique appointment ID
    appointment_id = f"APT-{uuid.uuid4().hex[:8].upper()}"
    
    # Get doctor's consultation fee (you can add this to User model or DoctorProfile)
    consultation_fee = getattr(doctor, 'consultation_fee', 500.00)  # Default fee
    
    # Create appointment
    new_appointment = Appointment(
        appointment_id=appointment_id,
        tenant_id=tenant_id,
        patient_id=appointment_data.patient_id,
        doctor_user_id=appointment_data.doctor_user_id,
        department_id=appointment_data.department_id,
        appointment_date=appointment_data.appointment_date,
        start_time=appointment_data.start_time,
        end_time=appointment_data.end_time,
        reason=appointment_data.reason,
        consultation_fee=consultation_fee,
        status=AppointmentStatus.SCHEDULED
    )
    
    db.add(new_appointment)
    await db.commit()
    await db.refresh(new_appointment)
    
    return new_appointment

async def get_appointment_by_id(
    db: AsyncSession,
    appointment_id: int,
    tenant_id: int
) -> Optional[Appointment]:
    """Get appointment by ID (tenant-isolated)"""
    query = select(Appointment).where(
        Appointment.id == appointment_id,
        Appointment.tenant_id == tenant_id
    )
    result = await db.execute(query)
    return result.scalar_one_or_none()

async def get_appointments(
    db: AsyncSession,
    tenant_id: int,
    skip: int = 0,
    limit: int = 20,
    patient_id: Optional[int] = None,
    doctor_user_id: Optional[int] = None,
    status: Optional[AppointmentStatus] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None
) -> List[Appointment]:
    """Get appointments with filters (tenant-isolated)"""
    query = select(Appointment).where(Appointment.tenant_id == tenant_id)
    
    if patient_id:
        query = query.where(Appointment.patient_id == patient_id)
    if doctor_user_id:
        query = query.where(Appointment.doctor_user_id == doctor_user_id)
    if status:
        query = query.where(Appointment.status == status)
    if date_from:
        query = query.where(Appointment.appointment_date >= date_from)
    if date_to:
        query = query.where(Appointment.appointment_date <= date_to)
    
    query = query.offset(skip).limit(limit).order_by(Appointment.appointment_date.desc())
    
    result = await db.execute(query)
    return result.scalars().all()

async def update_appointment(
    db: AsyncSession,
    appointment_id: int,
    appointment_data: AppointmentUpdate,
    tenant_id: int
) -> Optional[Appointment]:
    """Update an appointment (tenant-isolated)"""
    appointment = await get_appointment_by_id(db, appointment_id, tenant_id)
    
    if not appointment:
        raise NotFoundException("Appointment not found")
    
    # If rescheduling, check slot availability
    if appointment_data.start_time and appointment_data.end_time:
        is_available = await check_slot_availability(
            db,
            appointment.doctor_user_id,
            appointment_data.start_time,
            appointment_data.end_time,
            tenant_id,
            exclude_appointment_id=appointment_id
        )
        
        if not is_available:
            raise SlotConflictException("New time slot is already booked")
    
    # Update fields
    update_data = appointment_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(appointment, field, value)
    
    await db.commit()
    await db.refresh(appointment)
    
    return appointment

async def cancel_appointment(
    db: AsyncSession,
    appointment_id: int,
    tenant_id: int,
    cancellation_reason: str
) -> Optional[Appointment]:
    """Cancel an appointment (tenant-isolated)"""
    appointment = await get_appointment_by_id(db, appointment_id, tenant_id)
    
    if not appointment:
        raise NotFoundException("Appointment not found")
    
    appointment.status = AppointmentStatus.CANCELLED
    appointment.cancelled_at = datetime.utcnow()
    appointment.cancellation_reason = cancellation_reason
    
    await db.commit()
    await db.refresh(appointment)
    
    return appointment

async def get_doctor_appointments(
    db: AsyncSession,
    doctor_user_id: int,
    tenant_id: int,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 20
) -> List[Appointment]:
    """Get all appointments for a specific doctor"""
    return await get_appointments(
        db=db,
        tenant_id=tenant_id,
        doctor_user_id=doctor_user_id,
        date_from=date_from,
        date_to=date_to,
        skip=skip,
        limit=limit
    )

async def get_patient_appointments(
    db: AsyncSession,
    patient_id: int,
    tenant_id: int,
    skip: int = 0,
    limit: int = 20
) -> List[Appointment]:
    """Get all appointments for a specific patient"""
    return await get_appointments(
        db=db,
        tenant_id=tenant_id,
        patient_id=patient_id,
        skip=skip,
        limit=limit
    )