# app/models/department.py (INTEGRATED VERSION)
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Department(Base):
    __tablename__ = 'departments'
    
    id = Column(Integer, primary_key=True, index=True)
    
    # 🔗 TENANT ISOLATION
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # 🔗 HOSPITAL RELATIONSHIP (Optional, for backward compatibility)
    hospital_id = Column(Integer, ForeignKey("hospitals.id"), nullable=True)
    
    # Department Info
    department_code = Column(String(20), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    
    # Department Head (FK to User with role=DOCTOR or HOSPITAL_ADMIN)
    head_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Contact
    contact_number = Column(String(20))
    email = Column(String(255))
    location = Column(String(100))
    floor = Column(String(50))
    building = Column(String(100))
    
    # Status
    is_active = Column(Integer, default=1)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 📊 RELATIONSHIPS
    tenant = relationship("Tenant", back_populates="departments")
    hospital = relationship("Hospital", back_populates="departments", foreign_keys=[hospital_id])
    head = relationship("User", foreign_keys=[head_user_id], back_populates="headed_departments")
    users = relationship("User", back_populates="department", foreign_keys="User.department_id")
    appointments = relationship("Appointment", back_populates="department")
    
    # 🔍 INDEXES
    __table_args__ = (
        Index('idx_tenant_dept', 'tenant_id', 'department_code'),
    )
    
    def __repr__(self):
        return f"<Department {self.name}>"