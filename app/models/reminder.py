# app/models/reminder.py (INTEGRATED VERSION)
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
from app.core.enums import ReminderType, ReminderStatus

class Reminder(Base):
    __tablename__ = 'reminders'
    
    id = Column(Integer, primary_key=True, index=True)
    
    # 🔗 TENANT ISOLATION
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # 🔗 APPOINTMENT RELATIONSHIP
    appointment_id = Column(Integer, ForeignKey('appointments.id'), nullable=False, index=True)
    
    # Reminder Details
    reminder_type = Column(Enum(ReminderType), nullable=False)
    reminder_status = Column(Enum(ReminderStatus), default=ReminderStatus.PENDING, index=True)
    
    scheduled_at = Column(DateTime, nullable=False, index=True)
    sent_at = Column(DateTime)
    
    message = Column(Text)
    recipient_email = Column(String(255))
    recipient_phone = Column(String(20))
    
    # Error Tracking
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 📊 RELATIONSHIPS
    tenant = relationship("Tenant")
    appointment = relationship("Appointment", back_populates="reminders")
    
    # 🔍 INDEXES
    __table_args__ = (
        Index('idx_tenant_reminder_status', 'tenant_id', 'reminder_status', 'scheduled_at'),
    )
    
    def __repr__(self):
        return f"<Reminder {self.id} - {self.reminder_type}>"