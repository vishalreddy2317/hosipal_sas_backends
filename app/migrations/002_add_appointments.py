# migrations/002_add_appointments.py
"""
Migration to add appointment system tables with FK relationships to existing auth system
Run AFTER: 001_add_multitenant_2fa.py
"""

from sqlalchemy import text
from app.database import engine
import asyncio

async def upgrade():
    """Add appointment tables with proper FK relationships"""
    
    async with engine.begin() as conn:
        
        print("📋 Creating patient_master table...")
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS patient_master (
                id SERIAL PRIMARY KEY,
                patient_id VARCHAR(50) UNIQUE NOT NULL,
                tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                user_id INTEGER UNIQUE REFERENCES users(id) ON DELETE SET NULL,
                
                first_name VARCHAR(100) NOT NULL,
                last_name VARCHAR(100) NOT NULL,
                email VARCHAR(255),
                phone VARCHAR(20) NOT NULL,
                date_of_birth DATE,
                gender VARCHAR(10),
                
                address TEXT,
                city VARCHAR(100),
                state VARCHAR(100),
                zip_code VARCHAR(20),
                
                emergency_contact VARCHAR(20),
                emergency_contact_name VARCHAR(200),
                blood_group VARCHAR(5),
                medical_history TEXT,
                allergies TEXT,
                
                is_active INTEGER DEFAULT 1,
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """))
        
        print("📋 Creating appointments table...")
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS appointments (
                id SERIAL PRIMARY KEY,
                appointment_id VARCHAR(50) UNIQUE NOT NULL,
                tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                
                patient_id INTEGER NOT NULL REFERENCES patient_master(id) ON DELETE CASCADE,
                doctor_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
                
                appointment_date TIMESTAMP NOT NULL,
                start_time TIMESTAMP NOT NULL,
                end_time TIMESTAMP NOT NULL,
                
                status VARCHAR(20) DEFAULT 'SCHEDULED',
                reason TEXT,
                notes TEXT,
                
                consultation_fee NUMERIC(10, 2),
                is_follow_up INTEGER DEFAULT 0,
                parent_appointment_id INTEGER REFERENCES appointments(id),
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP,
                cancelled_at TIMESTAMP,
                cancellation_reason TEXT
            );
        """))
        
        print("📋 Creating payments table...")
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS payments (
                id SERIAL PRIMARY KEY,
                payment_id VARCHAR(50) UNIQUE NOT NULL,
                tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                
                appointment_id INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
                patient_id INTEGER NOT NULL REFERENCES patient_master(id),
                
                amount NUMERIC(10, 2) NOT NULL,
                payment_method VARCHAR(50),
                payment_status VARCHAR(20) DEFAULT 'PENDING',
                transaction_id VARCHAR(100) UNIQUE,
                payment_date TIMESTAMP,
                
                payment_gateway VARCHAR(50),
                gateway_response TEXT,
                notes TEXT,
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP
            );
        """))
        
        print("📋 Creating reminders table...")
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS reminders (
                id SERIAL PRIMARY KEY,
                tenant_id INTEGER NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                appointment_id INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
                
                reminder_type VARCHAR(20) NOT NULL,
                reminder_status VARCHAR(20) DEFAULT 'PENDING',
                
                scheduled_at TIMESTAMP NOT NULL,
                sent_at TIMESTAMP,
                
                message TEXT,
                recipient_email VARCHAR(255),
                recipient_phone VARCHAR(20),
                
                error_message TEXT,
                retry_count INTEGER DEFAULT 0,
                
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP
            );
        """))
        
        print("📋 Updating departments table to add tenant_id...")
        await conn.execute(text("""
            ALTER TABLE departments 
            ADD COLUMN IF NOT EXISTS tenant_id INTEGER REFERENCES tenants(id) ON DELETE CASCADE,
            ADD COLUMN IF NOT EXISTS head_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL;
        """))
        
        print("🔍 Creating indexes for performance...")
        
        # Patient indexes
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_patient_tenant ON patient_master(tenant_id, id);
            CREATE INDEX IF NOT EXISTS idx_patient_email ON patient_master(tenant_id, email);
            CREATE INDEX IF NOT EXISTS idx_patient_phone ON patient_master(tenant_id, phone);
            CREATE INDEX IF NOT EXISTS idx_patient_user ON patient_master(user_id);
        """))
        
        # Appointment indexes
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_appointment_tenant_date ON appointments(tenant_id, appointment_date);
            CREATE INDEX IF NOT EXISTS idx_appointment_doctor_date ON appointments(doctor_user_id, appointment_date);
            CREATE INDEX IF NOT EXISTS idx_appointment_patient_date ON appointments(patient_id, appointment_date);
            CREATE INDEX IF NOT EXISTS idx_appointment_status ON appointments(tenant_id, status);
            CREATE INDEX IF NOT EXISTS idx_appointment_id ON appointments(appointment_id);
        """))
        
        # Payment indexes
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_payment_tenant_status ON payments(tenant_id, payment_status);
            CREATE INDEX IF NOT EXISTS idx_payment_transaction ON payments(transaction_id);
            CREATE INDEX IF NOT EXISTS idx_payment_appointment ON payments(appointment_id);
        """))
        
        # Reminder indexes
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_reminder_tenant_status_scheduled 
                ON reminders(tenant_id, reminder_status, scheduled_at);
            CREATE INDEX IF NOT EXISTS idx_reminder_appointment ON reminders(appointment_id);
        """))
        
        # Department indexes
        await conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_dept_tenant ON departments(tenant_id);
        """))
        
        await conn.commit()
        print("✅ Appointment system migration completed successfully!")

async def downgrade():
    """Rollback appointment tables"""
    async with engine.begin() as conn:
        print("⚠️  Rolling back appointment system...")
        
        await conn.execute(text("DROP TABLE IF EXISTS reminders CASCADE;"))
        await conn.execute(text("DROP TABLE IF EXISTS payments CASCADE;"))
        await conn.execute(text("DROP TABLE IF EXISTS appointments CASCADE;"))
        await conn.execute(text("DROP TABLE IF EXISTS patient_master CASCADE;"))
        
        await conn.execute(text("""
            ALTER TABLE departments 
            DROP COLUMN IF EXISTS tenant_id CASCADE,
            DROP COLUMN IF EXISTS head_user_id CASCADE;
        """))
        
        await conn.commit()
        print("⚠️  Appointment system migration rolled back!")

if __name__ == "__main__":
    print("🚀 Running appointment system migration...")
    asyncio.run(upgrade())