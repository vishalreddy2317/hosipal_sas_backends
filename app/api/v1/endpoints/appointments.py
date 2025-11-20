# app/api/v1/endpoints/appointments.py (INTEGRATED VERSION)
from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentUpdate,
    AppointmentResponse,
    AppointmentCancel
)
from app.crud import appointments as crud
from app.core.exceptions import SlotConflictException, NotFoundException
from app.core.enums import AppointmentStatus
from app.models.user import User
from app.api.v1.deps import get_current_user, require_tenant
from typing import List, Optional
from datetime import datetime

router = APIRouter(prefix="/appointments", tags=["Appointments"])

@router.post("/", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    appointment: AppointmentCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new appointment
    - Requires authentication
    - Tenant-isolated
    - Checks for slot conflicts
    """
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tenant identification required"
        )
    
    try:
        new_appointment = await crud.create_appointment(
            db, 
            appointment, 
            tenant_id,
            current_user.id
        )
        return new_appointment
    except SlotConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e.detail))
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e.detail))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/", response_model=List[AppointmentResponse])
async def get_appointments(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    patient_id: Optional[int] = None,
    doctor_user_id: Optional[int] = None,
    status: Optional[AppointmentStatus] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of appointments with optional filters
    - Tenant-isolated
    - Doctors can only see their appointments
    - Admins can see all
    """
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tenant identification required"
        )
    
    # If user is a doctor, only show their appointments
    if current_user.role.value == "doctor" and not doctor_user_id:
        doctor_user_id = current_user.id
    
    appointments = await crud.get_appointments(
        db=db,
        tenant_id=tenant_id,
        skip=skip,
        limit=limit,
        patient_id=patient_id,
        doctor_user_id=doctor_user_id,
        status=status,
        date_from=date_from,
        date_to=date_to
    )
    return appointments

@router.get("/{appointment_id}", response_model=AppointmentResponse)
async def get_appointment(
    appointment_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get appointment by ID (tenant-isolated)"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    appointment = await crud.get_appointment_by_id(db, appointment_id, tenant_id)
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Appointment not found"
        )
    
    # Check if user has permission to view this appointment
    if current_user.role.value == "doctor":
        if appointment.doctor_user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
    
    return appointment

@router.put("/{appointment_id}", response_model=AppointmentResponse)
async def update_appointment(
    appointment_id: int,
    appointment_data: AppointmentUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update an appointment (tenant-isolated)"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    try:
        updated = await crud.update_appointment(
            db, 
            appointment_id, 
            appointment_data,
            tenant_id
        )
        return updated
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e.detail))
    except SlotConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e.detail))

@router.post("/{appointment_id}/cancel", response_model=AppointmentResponse)
async def cancel_appointment(
    appointment_id: int,
    cancel_data: AppointmentCancel,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel an appointment"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    try:
        cancelled = await crud.cancel_appointment(
            db,
            appointment_id,
            tenant_id,
            cancel_data.cancellation_reason
        )
        return cancelled
    except NotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e.detail))

@router.get("/doctor/my-appointments", response_model=List[AppointmentResponse])
async def get_my_appointments_as_doctor(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current doctor's appointments
    - Only accessible by doctors
    """
    if current_user.role.value != "doctor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only doctors can access this endpoint"
        )
    
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    appointments = await crud.get_doctor_appointments(
        db=db,
        doctor_user_id=current_user.id,
        tenant_id=tenant_id,
        date_from=date_from,
        date_to=date_to,
        skip=skip,
        limit=limit
    )
    return appointments