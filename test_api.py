"""
Test script for Supabase API endpoints
Run this after starting the server with: uvicorn main:app --reload
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_user_creation():
    """Test creating a user"""
    print("\n" + "="*60)
    print("TEST: Creating a user")
    print("="*60)
    
    response = requests.post(f"{BASE_URL}/api/users", json={
        "email": "test@example.com",
        "name": "Test User"
    })
    
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        return data.get("user", {}).get("id")
    return None

def test_get_user(user_id):
    """Test getting user by ID"""
    print("\n" + "="*60)
    print("TEST: Getting user by ID")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/api/users/{user_id}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_user_info(user_id):
    """Test creating and retrieving user info"""
    print("\n" + "="*60)
    print("TEST: Creating user info")
    print("="*60)
    
    user_info_fields = [
        {"field_name": "first_name", "field_value": "John", "category": "personal"},
        {"field_name": "last_name", "field_value": "Doe", "category": "personal"},
        {"field_name": "email", "field_value": "john@example.com", "category": "contact"},
        {"field_name": "phone", "field_value": "555-1234", "category": "contact"},
        {"field_name": "address", "field_value": "123 Main St", "category": "contact"},
    ]
    
    for info in user_info_fields:
        response = requests.post(f"{BASE_URL}/api/users/{user_id}/info", json=info)
        print(f"  {info['field_name']}: {response.status_code}")
    
    # Get user info
    print("\n" + "="*60)
    print("TEST: Getting user info")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/api/users/{user_id}/info")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Get user info as dict
    print("\n" + "="*60)
    print("TEST: Getting user info as dictionary")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/api/users/{user_id}/info/dict")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_form_creation(user_id):
    """Test creating a form"""
    print("\n" + "="*60)
    print("TEST: Creating a form")
    print("="*60)
    
    response = requests.post(f"{BASE_URL}/api/users/{user_id}/forms", json={
        "form_name": "Test Form",
        "form_data": {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com"
        }
    })
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    if response.status_code == 200:
        return response.json().get("form", {}).get("id")
    return None

def test_get_user_forms(user_id):
    """Test getting all user forms"""
    print("\n" + "="*60)
    print("TEST: Getting user forms")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/api/users/{user_id}/forms")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Found {len(data.get('forms', []))} forms")
    print(f"Response: {json.dumps(data, indent=2)}")

def main():
    """Run all tests"""
    print("\n" + "🧪 " + "="*58)
    print("  Supabase API Test Suite")
    print("="*60)
    print("\nMake sure the server is running: uvicorn main:app --reload")
    print("="*60)
    
    # Test user endpoints
    user_id = test_user_creation()
    
    if not user_id:
        print("\n❌ User creation failed. Make sure:")
        print("  1. The server is running")
        print("  2. Supabase tables are created")
        print("  3. .env file has correct credentials")
        return
    
    test_get_user(user_id)
    test_user_info(user_id)
    
    # Test form endpoints
    form_id = test_form_creation(user_id)
    if form_id:
        test_get_user_forms(user_id)
    
    print("\n" + "="*60)
    print("✅ All tests completed!")
    print("="*60)
    print(f"\nTest user ID: {user_id}")
    if form_id:
        print(f"Test form ID: {form_id}")

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Cannot connect to server")
        print("Make sure the server is running:")
        print("  uvicorn main:app --reload")
    except Exception as e:
        print(f"\n❌ Error: {e}")


