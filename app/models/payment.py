# app/models/payment.py (INTEGRATED VERSION)
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric, Enum, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
from app.core.enums import PaymentStatus

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(String(50), unique=True, nullable=False, index=True)
    
    # 🔗 TENANT ISOLATION
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    
    # 🔗 RELATIONSHIPS
    appointment_id = Column(Integer, ForeignKey('appointments.id'), nullable=False, index=True)
    patient_id = Column(Integer, ForeignKey('patient_master.id'), nullable=False)
    
    # Payment Details
    amount = Column(Numeric(10, 2), nullable=False)
    payment_method = Column(String(50))  # CASH, CARD, UPI, INSURANCE, ONLINE
    payment_status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, index=True)
    transaction_id = Column(String(100), unique=True, index=True)
    payment_date = Column(DateTime)
    
    # Additional Info
    payment_gateway = Column(String(50))  # Razorpay, Stripe, PayPal
    gateway_response = Column(Text)
    notes = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 📊 RELATIONSHIPS
    tenant = relationship("Tenant")
    appointment = relationship("Appointment", back_populates="payment")
    patient = relationship("PatientMaster")
    
    # 🔍 INDEXES
    __table_args__ = (
        Index('idx_tenant_payment', 'tenant_id', 'payment_status'),
    )
    
    def __repr__(self):
        return f"<Payment {self.payment_id}>"