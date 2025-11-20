# app/models/user.py (ADD THESE RELATIONSHIPS)

# Add to the existing User model:

class User(Base):
    __tablename__ = "users"
    
    # ... (all existing fields remain) ...
    
    # 🆕 NEW RELATIONSHIPS for Appointments
    patient_profile = relationship(
        "PatientMaster", 
        back_populates="user", 
        uselist=False,
        foreign_keys="PatientMaster.user_id"
    )
    
    doctor_appointments = relationship(
        "Appointment",
        back_populates="doctor",
        foreign_keys="Appointment.doctor_user_id",
        cascade="all, delete-orphan"
    )
    
    headed_departments = relationship(
        "Department",
        back_populates="head",
        foreign_keys="Department.head_user_id"
    )
    
    # ... (keep all existing relationships) ...