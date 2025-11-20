# app/crud/patients.py (INTEGRATED VERSION with Tenant Isolation)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.models.patient_master import PatientMaster
from app.schemas.patient import PatientCreate, PatientUpdate
from app.core.exceptions import NotFoundException
from typing import List, Optional
import uuid

async def create_patient(
    db: AsyncSession, 
    patient_data: PatientCreate,
    tenant_id: int
) -> PatientMaster:
    """Create a new patient (tenant-isolated)"""
    
    # Check if email already exists in this tenant
    if patient_data.email:
        existing = await get_patient_by_email(db, patient_data.email, tenant_id)
        if existing:
            raise ValueError("Patient with this email already exists in your organization")
    
    # Check if phone already exists in this tenant
    existing_phone = await get_patient_by_phone(db, patient_data.phone, tenant_id)
    if existing_phone:
        raise ValueError("Patient with this phone already exists in your organization")
    
    patient_id = f"PAT-{uuid.uuid4().hex[:8].upper()}"
    
    new_patient = PatientMaster(
        patient_id=patient_id,
        tenant_id=tenant_id,
        **patient_data.dict()
    )
    
    db.add(new_patient)
    await db.commit()
    await db.refresh(new_patient)
    
    return new_patient

async def get_patient_by_id(
    db: AsyncSession, 
    patient_id: int,
    tenant_id: int
) -> Optional[PatientMaster]:
    """Get patient by ID (tenant-isolated)"""
    query = select(PatientMaster).where(
        PatientMaster.id == patient_id,
        PatientMaster.tenant_id == tenant_id
    )
    result = await db.execute(query)
    return result.scalar_one_or_none()

async def get_patients(
    db: AsyncSession,
    tenant_id: int,
    skip: int = 0,
    limit: int = 20,
    search: Optional[str] = None,
    is_active: int = 1
) -> List[PatientMaster]:
    """Get list of patients with optional search (tenant-isolated)"""
    query = select(PatientMaster).where(
        PatientMaster.tenant_id == tenant_id,
        PatientMaster.is_active == is_active
    )
    
    if search:
        search_filter = or_(
            PatientMaster.first_name.ilike(f"%{search}%"),
            PatientMaster.last_name.ilike(f"%{search}%"),
            PatientMaster.email.ilike(f"%{search}%"),
            PatientMaster.phone.ilike(f"%{search}%"),
            PatientMaster.patient_id.ilike(f"%{search}%")
        )
        query = query.where(search_filter)
    
    query = query.offset(skip).limit(limit).order_by(PatientMaster.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()

async def update_patient(
    db: AsyncSession,
    patient_id: int,
    patient_data: PatientUpdate,
    tenant_id: int
) -> Optional[PatientMaster]:
    """Update patient information (tenant-isolated)"""
    patient = await get_patient_by_id(db, patient_id, tenant_id)
    
    if not patient:
        raise NotFoundException("Patient not found")
    
    update_data = patient_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(patient, field, value)
    
    await db.commit()
    await db.refresh(patient)
    
    return patient

async def deactivate_patient(
    db: AsyncSession, 
    patient_id: int,
    tenant_id: int
) -> None:
    """Deactivate a patient (soft delete) (tenant-isolated)"""
    patient = await get_patient_by_id(db, patient_id, tenant_id)
    
    if not patient:
        raise NotFoundException("Patient not found")
    
    patient.is_active = 0
    await db.commit()

async def get_patient_by_email(
    db: AsyncSession, 
    email: str,
    tenant_id: int
) -> Optional[PatientMaster]:
    """Get patient by email (tenant-isolated)"""
    query = select(PatientMaster).where(
        PatientMaster.email == email,
        PatientMaster.tenant_id == tenant_id
    )
    result = await db.execute(query)
    return result.scalar_one_or_none()

async def get_patient_by_phone(
    db: AsyncSession, 
    phone: str,
    tenant_id: int
) -> Optional[PatientMaster]:
    """Get patient by phone (tenant-isolated)"""
    query = select(PatientMaster).where(
        PatientMaster.phone == phone,
        PatientMaster.tenant_id == tenant_id
    )
    result = await db.execute(query)
    return result.scalar_one_or_none()