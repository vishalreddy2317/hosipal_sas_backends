# app/models/patient_master.py (INTEGRATED VERSION)
from sqlalchemy import Column, Integer, String, DateTime, Date, Text, ForeignKey, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class PatientMaster(Base):
    __tablename__ = "patient_master"
    
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String(50), unique=True, index=True, nullable=False)
    
    # 🔗 TENANT ISOLATION
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # 🔗 OPTIONAL: Link to User (for patient portal access)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, unique=True)
    
    # Personal Information
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), index=True)
    phone = Column(String(20), nullable=False)
    date_of_birth = Column(Date)
    gender = Column(String(10))
    
    # Address
    address = Column(Text)
    city = Column(String(100))
    state = Column(String(100))
    zip_code = Column(String(20))
    
    # Emergency & Medical
    emergency_contact = Column(String(20))
    emergency_contact_name = Column(String(200))
    blood_group = Column(String(5))
    medical_history = Column(Text)
    allergies = Column(Text)
    
    # Status
    is_active = Column(Integer, default=1)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 📊 RELATIONSHIPS
    tenant = relationship("Tenant", back_populates="patients")
    user = relationship("User", back_populates="patient_profile", foreign_keys=[user_id])
    appointments = relationship("Appointment", back_populates="patient", cascade="all, delete-orphan")
    
    # 🔍 INDEXES
    __table_args__ = (
        Index('idx_tenant_patient', 'tenant_id', 'id'),
        Index('idx_patient_email', 'tenant_id', 'email'),
        Index('idx_patient_phone', 'tenant_id', 'phone'),
    )
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def __repr__(self):
        return f"<Patient {self.patient_id} - {self.full_name}>"