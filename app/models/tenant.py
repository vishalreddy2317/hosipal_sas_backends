# app/models/tenant.py (ADD THESE RELATIONSHIPS)

# Add to the existing Tenant model:

class Tenant(Base):
    __tablename__ = "tenants"
    
    # ... (all existing fields remain) ...
    
    # 🆕 NEW RELATIONSHIPS for Appointments
    patients = relationship("PatientMaster", back_populates="tenant", cascade="all, delete-orphan")
    appointments = relationship("Appointment", back_populates="tenant", cascade="all, delete-orphan")
    departments = relationship("Department", back_populates="tenant", cascade="all, delete-orphan")
    
    # ... (keep all existing relationships) ...