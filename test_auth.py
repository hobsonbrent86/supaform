"""
Test script for Supabase Authentication endpoints
Run this after starting the server with: uvicorn main:app --reload
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"

# Test credentials
TEST_EMAIL = f"test_{int(time.time())}@example.com"
TEST_PASSWORD = "SecurePassword123!"
TEST_NAME = "Test User"

def test_signup():
    """Test user signup"""
    print("\n" + "="*60)
    print("TEST: User Signup")
    print("="*60)
    
    response = requests.post(f"{BASE_URL}/api/auth/signup", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD,
        "name": TEST_NAME
    })
    
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        access_token = data.get("session", {}).get("access_token")
        user_id = data.get("user", {}).get("id")
        return access_token, user_id
    return None, None

def test_signin():
    """Test user signin"""
    print("\n" + "="*60)
    print("TEST: User Signin")
    print("="*60)
    
    response = requests.post(f"{BASE_URL}/api/auth/signin", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    # Don't print full tokens for security
    if "session" in data:
        session = data["session"].copy()
        if "access_token" in session:
            session["access_token"] = session["access_token"][:20] + "..."
        if "refresh_token" in session:
            session["refresh_token"] = session["refresh_token"][:20] + "..."
        print(f"Session: {json.dumps(session, indent=2)}")
        print(f"User: {json.dumps(data.get('user', {}), indent=2)}")
    else:
        print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        return data.get("session", {}).get("access_token")
    return None

def test_get_me(token):
    """Test getting current user info"""
    print("\n" + "="*60)
    print("TEST: Get Current User (GET /api/auth/me)")
    print("="*60)
    
    response = requests.get(
        f"{BASE_URL}/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 200

def test_protected_endpoint(token, user_id):
    """Test accessing a protected endpoint"""
    print("\n" + "="*60)
    print("TEST: Protected Endpoint (Save User Info)")
    print("="*60)
    
    response = requests.post(
        f"{BASE_URL}/api/users/{user_id}/info",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "field_name": "first_name",
            "field_value": "John",
            "category": "personal"
        }
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 200

def test_get_user_info(token, user_id):
    """Test getting user info"""
    print("\n" + "="*60)
    print("TEST: Get User Info")
    print("="*60)
    
    # Add some more info first
    fields = [
        {"field_name": "last_name", "field_value": "Doe", "category": "personal"},
        {"field_name": "email", "field_value": TEST_EMAIL, "category": "contact"},
        {"field_name": "phone", "field_value": "555-1234", "category": "contact"},
    ]
    
    for field in fields:
        requests.post(
            f"{BASE_URL}/api/users/{user_id}/info",
            headers={"Authorization": f"Bearer {token}"},
            json=field
        )
    
    # Now get all info
    response = requests.get(
        f"{BASE_URL}/api/users/{user_id}/info",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 200

def test_unauthorized_access():
    """Test accessing protected endpoint without auth"""
    print("\n" + "="*60)
    print("TEST: Unauthorized Access (Should Fail)")
    print("="*60)
    
    response = requests.get(f"{BASE_URL}/api/auth/me")
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 403  # Should fail

def test_wrong_user_access(token, user_id):
    """Test accessing another user's data"""
    print("\n" + "="*60)
    print("TEST: Access Another User's Data (Should Fail)")
    print("="*60)
    
    fake_user_id = "00000000-0000-0000-0000-000000000000"
    
    response = requests.get(
        f"{BASE_URL}/api/users/{fake_user_id}/info",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 403  # Should fail with forbidden

def test_password_reset():
    """Test password reset request"""
    print("\n" + "="*60)
    print("TEST: Password Reset Request")
    print("="*60)
    
    response = requests.post(
        f"{BASE_URL}/api/auth/reset-password",
        json={"email": TEST_EMAIL}
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 200

def main():
    """Run all auth tests"""
    print("\n" + "🔐 " + "="*58)
    print("  Supabase Authentication Test Suite")
    print("="*60)
    print(f"\nTest Email: {TEST_EMAIL}")
    print("Make sure the server is running: uvicorn main:app --reload")
    print("="*60)
    
    results = {}
    
    # Test 1: Signup
    access_token, user_id = test_signup()
    results["signup"] = access_token is not None
    
    if not access_token:
        print("\n❌ Signup failed. Make sure:")
        print("  1. The server is running")
        print("  2. Supabase tables are created (migration 001)")
        print("  3. Supabase auth is enabled (migration 002)")
        print("  4. .env file has correct credentials")
        return
    
    # Test 2: Get current user
    results["get_me"] = test_get_me(access_token)
    
    # Test 3: Protected endpoint
    results["protected_endpoint"] = test_protected_endpoint(access_token, user_id)
    
    # Test 4: Get user info
    results["get_user_info"] = test_get_user_info(access_token, user_id)
    
    # Test 5: Signin (using the same user)
    signin_token = test_signin()
    results["signin"] = signin_token is not None
    
    # Test 6: Unauthorized access (should fail)
    results["unauthorized_fails"] = test_unauthorized_access()
    
    # Test 7: Access another user's data (should fail)
    results["wrong_user_fails"] = test_wrong_user_access(access_token, user_id)
    
    # Test 8: Password reset
    results["password_reset"] = test_password_reset()
    
    # Summary
    print("\n" + "="*60)
    print("📊 Test Results Summary")
    print("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, passed_test in results.items():
        status = "✅ PASS" if passed_test else "❌ FAIL"
        print(f"{status} - {test_name.replace('_', ' ').title()}")
    
    print("\n" + "="*60)
    print(f"Result: {passed}/{total} tests passed")
    print("="*60)
    
    if passed == total:
        print("\n🎉 All tests passed! Authentication is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the output above for details.")
    
    print(f"\n💡 Test user created: {TEST_EMAIL}")
    print(f"   User ID: {user_id}")
    print(f"\nYou can verify in Supabase Dashboard:")
    print("   https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/auth/users")

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Cannot connect to server")
        print("Make sure the server is running:")
        print("  uvicorn main:app --reload")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


