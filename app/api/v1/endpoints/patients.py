# app/api/v1/endpoints/patients.py (INTEGRATED VERSION)
from fastapi import APIRouter, Depends, HTTPException, Query, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.patient import PatientCreate, PatientUpdate, PatientResponse
from app.crud import patients as crud
from app.core.exceptions import NotFoundException
from app.models.user import User
from app.api.v1.deps import get_current_user, require_tenant
from typing import List, Optional

router = APIRouter(prefix="/patients", tags=["Patients"])

@router.post("/", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(
    patient: PatientCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new patient (tenant-isolated)"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tenant identification required"
        )
    
    try:
        new_patient = await crud.create_patient(db, patient, tenant_id)
        return new_patient
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/", response_model=List[PatientResponse])
async def get_patients(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get list of patients (tenant-isolated)"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    patients = await crud.get_patients(
        db=db,
        tenant_id=tenant_id,
        skip=skip,
        limit=limit,
        search=search
    )
    return patients

@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get patient by ID (tenant-isolated)"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    patient = await crud.get_patient_by_id(db, patient_id, tenant_id)
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Patient not found"
        )
    return patient

@router.put("/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: int,
    patient_data: PatientUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update patient information (tenant-isolated)"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    try:
        updated = await crud.update_patient(db, patient_id, patient_data, tenant_id)
        return updated
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=str(e.detail)
        )

@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_patient(
    patient_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Deactivate a patient (soft delete) (tenant-isolated)"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    try:
        await crud.deactivate_patient(db, patient_id, tenant_id)
        return None
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=str(e.detail)
        )

@router.get("/{patient_id}/appointments")
async def get_patient_appointments(
    patient_id: int,
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all appointments for a patient (tenant-isolated)"""
    tenant_id = getattr(request.state, 'tenant_id', None)
    
    from app.crud import appointments as appointment_crud
    
    appointments = await appointment_crud.get_patient_appointments(
        db=db,
        patient_id=patient_id,
        tenant_id=tenant_id,
        skip=skip,
        limit=limit
    )
    return appointments