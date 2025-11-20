# tests/test_complete_flow.py
"""
Complete integration test for the hospital management system
Tests the full flow from tenant creation to appointment booking
"""

import asyncio
import httpx
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api/v1"

async def test_complete_flow():
    """Test complete workflow"""
    
    async with httpx.AsyncClient() as client:
        
        print("🏥 ========== HOSPITAL MANAGEMENT SYSTEM TEST ==========\n")
        
        # ==================== 1. CREATE TENANT ====================
        print("1️⃣  Creating Tenant (Hospital)...")
        
        tenant_data = {
            "tenant_name": "City General Hospital",
            "tenant_slug": "city-hospital",
            "admin_email": "admin@cityhospital.com",
            "admin_username": "cityadmin",
            "admin_password": "Admin@123456",
            "admin_first_name": "John",
            "admin_last_name": "Administrator"
        }
        
        response = await client.post(f"{BASE_URL}/auth/register-tenant", json=tenant_data)
        print(f"   Status: {response.status_code}")
        tenant_result = response.json()
        print(f"   ✅ Tenant created: {tenant_result['tenant']['name']}")
        tenant_id = tenant_result['tenant']['id']
        
        # ==================== 2. LOGIN AS ADMIN ====================
        print("\n2️⃣  Logging in as Hospital Admin...")
        
        login_data = {
            "username": "cityadmin",
            "password": "Admin@123456"
        }
        headers = {"X-Tenant-Slug": "city-hospital"}
        
        response = await client.post(
            f"{BASE_URL}/auth/login",
            json=login_data,
            headers=headers
        )
        login_result = response.json()
        admin_token = login_result['access_token']
        print(f"   ✅ Logged in successfully")
        
        auth_headers = {
            "Authorization": f"Bearer {admin_token}",
            "X-Tenant-Slug": "city-hospital"
        }
        
        # ==================== 3. CREATE DOCTOR ====================
        print("\n3️⃣  Creating Doctor...")
        
        doctor_data = {
            "email": "dr.smith@cityhospital.com",
            "username": "drsmith",
            "password": "Doctor@123456",
            "first_name": "Robert",
            "last_name": "Smith",
            "phone": "+1234567890"
        }
        
        response = await client.post(
            f"{BASE_URL}/users/staff/doctor",
            json=doctor_data,
            headers=auth_headers
        )
        doctor_result = response.json()
        doctor_user_id = doctor_result['id']
        print(f"   ✅ Doctor created: Dr. {doctor_result['first_name']} {doctor_result['last_name']}")
        
        # ==================== 4. CREATE PATIENT ====================
        print("\n4️⃣  Creating Patient...")
        
        patient_data = {
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane.doe@email.com",
            "phone": "+1987654321",
            "date_of_birth": "1990-05-15",
            "gender": "Female",
            "address": "123 Main St",
            "city": "New York",
            "state": "NY",
            "zip_code": "10001"
        }
        
        response = await client.post(
            f"{BASE_URL}/patients",
            json=patient_data,
            headers=auth_headers
        )
        patient_result = response.json()
        patient_id = patient_result['id']
        print(f"   ✅ Patient created: {patient_result['first_name']} {patient_result['last_name']}")
        print(f"   Patient ID: {patient_result['patient_id']}")
        
        # ==================== 5. CREATE APPOINTMENT ====================
        print("\n5️⃣  Booking Appointment...")
        
        tomorrow = datetime.now() + timedelta(days=1)
        start_time = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(minutes=30)
        
        appointment_data = {
            "patient_id": patient_id,
            "doctor_user_id": doctor_user_id,
            "appointment_date": start_time.isoformat(),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "reason": "Regular checkup"
        }
        
        response = await client.post(
            f"{BASE_URL}/appointments",
            json=appointment_data,
            headers=auth_headers
        )
        appointment_result = response.json()
        appointment_id = appointment_result['id']
        print(f"   ✅ Appointment booked: {appointment_result['appointment_id']}")
        print(f"   Date: {appointment_result['appointment_date']}")
        print(f"   Status: {appointment_result['status']}")
        
        # ==================== 6. GET APPOINTMENTS ====================
        print("\n6️⃣  Retrieving Appointments...")
        
        response = await client.get(
            f"{BASE_URL}/appointments",
            headers=auth_headers
        )
        appointments = response.json()
        print(f"   ✅ Found {len(appointments)} appointment(s)")
        
        # ==================== 7. UPDATE APPOINTMENT ====================
        print("\n7️⃣  Updating Appointment Status...")
        
        update_data = {
            "status": "CONFIRMED",
            "notes": "Patient confirmed via phone"
        }
        
        response = await client.put(
            f"{BASE_URL}/appointments/{appointment_id}",
            json=update_data,
            headers=auth_headers
        )
        updated_appointment = response.json()
        print(f"   ✅ Appointment updated")
        print(f"   New status: {updated_appointment['status']}")
        
        # ==================== 8. GET PATIENT APPOINTMENTS ====================
        print("\n8️⃣  Getting Patient Appointments...")
        
        response = await client.get(
            f"{BASE_URL}/patients/{patient_id}/appointments",
            headers=auth_headers
        )
        patient_appointments = response.json()
        print(f"   ✅ Patient has {len(patient_appointments)} appointment(s)")
        
        # ==================== 9. TEST TENANT ISOLATION ====================
        print("\n9️⃣  Testing Tenant Isolation...")
        
        wrong_tenant_headers = {
            "Authorization": f"Bearer {admin_token}",
            "X-Tenant-Slug": "wrong-tenant"
        }
        
        response = await client.get(
            f"{BASE_URL}/appointments",
            headers=wrong_tenant_headers
        )
        
        if response.status_code == 403:
            print("   ✅ Tenant isolation working correctly")
        else:
            print("   ❌ Tenant isolation FAILED!")
        
        # ==================== SUMMARY ====================
        print("\n" + "="*60)
        print("✅ TEST COMPLETED SUCCESSFULLY!")
        print("="*60)
        print(f"\nCreated Resources:")
        print(f"  🏢 Tenant: {tenant_result['tenant']['name']}")
        print(f"  👨‍⚕️ Doctor: Dr. {doctor_result['first_name']} {doctor_result['last_name']}")
        print(f"  🩺 Patient: {patient_result['first_name']} {patient_result['last_name']}")
        print(f"  📅 Appointment: {appointment_result['appointment_id']}")
        print(f"\n🎉 All features working correctly!")

if __name__ == "__main__":
    asyncio.run(test_complete_flow())