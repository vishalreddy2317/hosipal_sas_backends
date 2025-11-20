# app/models/appointment.py (INTEGRATED VERSION)
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum, Numeric, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
from app.core.enums import AppointmentStatus

class Appointment(Base):
    __tablename__ = 'appointments'
    
    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(String(50), unique=True, index=True, nullable=False)
    
    # 🔗 TENANT ISOLATION
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # 🔗 PATIENT RELATIONSHIP
    patient_id = Column(Integer, ForeignKey('patient_master.id'), nullable=False, index=True)
    
    # 🔗 DOCTOR RELATIONSHIP (Links to User with role=DOCTOR)
    doctor_user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # 🔗 DEPARTMENT RELATIONSHIP
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=True, index=True)
    
    # Appointment Details
    appointment_date = Column(DateTime, nullable=False, index=True)
    start_time = Column(DateTime, nullable=False, index=True)
    end_time = Column(DateTime, nullable=False, index=True)
    
    status = Column(Enum(AppointmentStatus), default=AppointmentStatus.SCHEDULED, index=True)
    reason = Column(Text)
    notes = Column(Text)
    
    consultation_fee = Column(Numeric(10, 2))
    is_follow_up = Column(Integer, default=0)
    parent_appointment_id = Column(Integer, ForeignKey('appointments.id'), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    cancelled_at = Column(DateTime(timezone=True))
    cancellation_reason = Column(Text)
    
    # 📊 RELATIONSHIPS
    tenant = relationship("Tenant", back_populates="appointments")
    patient = relationship("PatientMaster", back_populates="appointments")
    doctor = relationship("User", back_populates="doctor_appointments", foreign_keys=[doctor_user_id])
    department = relationship("Department", back_populates="appointments")
    payment = relationship("Payment", back_populates="appointment", uselist=False)
    reminders = relationship("Reminder", back_populates="appointment", cascade="all, delete-orphan")
    
    # 🔍 INDEXES for Performance
    __table_args__ = (
        Index('idx_tenant_appointment', 'tenant_id', 'appointment_date'),
        Index('idx_doctor_appointment', 'doctor_user_id', 'appointment_date'),
        Index('idx_patient_appointment', 'patient_id', 'appointment_date'),
        Index('idx_appointment_status', 'tenant_id', 'status'),
    )
    
    def __repr__(self):
        return f"<Appointment {self.appointment_id}>"