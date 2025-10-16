# Supabase Authentication Setup Guide

Complete guide for setting up Supabase Authentication in the Supaform application.

## 📋 Overview

The application now includes full authentication using Supabase Auth with:
- User signup and login
- JWT token-based authentication
- Password reset functionality
- Protected API endpoints
- Row Level Security (RLS) for data isolation

## 🚀 Setup Steps

### Step 1: Run Database Migrations

You need to run TWO migrations:

#### 1.1 Create Base Tables (If Not Already Done)

```sql
-- Run in Supabase SQL Editor
-- Copy content from: migrations/001_create_tables.sql
```

#### 1.2 Enable Supabase Auth Integration

```sql
-- Run in Supabase SQL Editor  
-- Copy content from: migrations/002_enable_supabase_auth.sql
```

**Direct link:** https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/sql

This migration:
- Creates a trigger to auto-create user records when users sign up
- Updates RLS policies to work with Supabase Auth
- Grants necessary permissions

### Step 2: Configure Email Settings (Optional)

For production, configure email templates in Supabase:

1. Go to: **Authentication > Email Templates**
2. Customize:
   - Confirmation email
   - Password reset email
   - Magic link email (optional)

### Step 3: Test Authentication

```bash
# Start the server
uvicorn main:app --reload

# In another terminal, test auth
python test_auth.py
```

## 🔑 Authentication Flow

### 1. User Signup

**Endpoint:** `POST /api/auth/signup`

```bash
curl -X POST "http://localhost:8000/api/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword123",
    "name": "John Doe"
  }'
```

**Response:**
```json
{
  "user": {
    "id": "uuid-here",
    "email": "user@example.com",
    "user_metadata": {"name": "John Doe"}
  },
  "session": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "...",
    "expires_at": 1234567890
  },
  "message": "User created successfully..."
}
```

### 2. User Login

**Endpoint:** `POST /api/auth/signin`

```bash
curl -X POST "http://localhost:8000/api/auth/signin" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword123"
  }'
```

**Response:**
```json
{
  "user": {
    "id": "uuid-here",
    "email": "user@example.com",
    "user_metadata": {"name": "John Doe"}
  },
  "session": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "...",
    "expires_at": 1234567890,
    "token_type": "Bearer"
  }
}
```

### 3. Making Authenticated Requests

Include the `access_token` in the Authorization header:

```bash
curl -X GET "http://localhost:8000/api/auth/me" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

### 4. Token Refresh

When the access token expires, use the refresh token:

```bash
curl -X POST "http://localhost:8000/api/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "your-refresh-token-here"
  }'
```

### 5. Password Reset

```bash
curl -X POST "http://localhost:8000/api/auth/reset-password" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com"
  }'
```

## 🛡️ Protected Endpoints

All these endpoints now require authentication:

### User Endpoints
- `GET /api/users/{user_id}` - Get user (own data only)
- `GET /api/users/email/{email}` - Get user by email

### User Info Endpoints
- `POST /api/users/{user_id}/info` - Save user info
- `GET /api/users/{user_id}/info` - Get user info
- `GET /api/users/{user_id}/info/dict` - Get user info as dict

### Form Endpoints
- `POST /api/users/{user_id}/forms` - Create form
- `GET /api/users/{user_id}/forms` - Get user's forms
- `GET /api/forms/{form_id}` - Get specific form
- `DELETE /api/forms/{form_id}` - Delete form

### Form Processing
- `POST /api/fill-form` - Process form (optional auth, saves if authenticated)

## 💻 Client Implementation Examples

### JavaScript / React

```javascript
// 1. Sign up
const signup = async (email, password, name) => {
  const response = await fetch('http://localhost:8000/api/auth/signup', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, name })
  });
  const data = await response.json();
  
  // Store tokens
  localStorage.setItem('access_token', data.session.access_token);
  localStorage.setItem('refresh_token', data.session.refresh_token);
  
  return data;
};

// 2. Sign in
const signin = async (email, password) => {
  const response = await fetch('http://localhost:8000/api/auth/signin', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password })
  });
  const data = await response.json();
  
  // Store tokens
  localStorage.setItem('access_token', data.session.access_token);
  localStorage.setItem('refresh_token', data.session.refresh_token);
  
  return data;
};

// 3. Make authenticated request
const getMyInfo = async () => {
  const token = localStorage.getItem('access_token');
  
  const response = await fetch('http://localhost:8000/api/auth/me', {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  
  if (response.status === 401) {
    // Token expired, refresh it
    await refreshToken();
    return getMyInfo(); // Retry
  }
  
  return response.json();
};

// 4. Refresh token
const refreshToken = async () => {
  const refreshToken = localStorage.getItem('refresh_token');
  
  const response = await fetch('http://localhost:8000/api/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken })
  });
  const data = await response.json();
  
  // Update tokens
  localStorage.setItem('access_token', data.access_token);
  localStorage.setItem('refresh_token', data.refresh_token);
  
  return data;
};

// 5. Upload and process form (authenticated)
const uploadForm = async (file) => {
  const token = localStorage.getItem('access_token');
  const formData = new FormData();
  formData.append('file', file);
  
  const response = await fetch('http://localhost:8000/api/fill-form', {
    method: 'POST',
    headers: { 'Authorization': `Bearer ${token}` },
    body: formData
  });
  
  // Response is image blob
  const blob = await response.blob();
  return URL.createObjectURL(blob);
};
```

### Python

```python
import requests

class SupaformClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.access_token = None
        self.refresh_token = None
    
    def signup(self, email, password, name=None):
        response = requests.post(f"{self.base_url}/api/auth/signup", json={
            "email": email,
            "password": password,
            "name": name
        })
        data = response.json()
        
        if response.status_code == 200:
            self.access_token = data["session"]["access_token"]
            self.refresh_token = data["session"]["refresh_token"]
        
        return data
    
    def signin(self, email, password):
        response = requests.post(f"{self.base_url}/api/auth/signin", json={
            "email": email,
            "password": password
        })
        data = response.json()
        
        if response.status_code == 200:
            self.access_token = data["session"]["access_token"]
            self.refresh_token = data["session"]["refresh_token"]
        
        return data
    
    def get_headers(self):
        return {"Authorization": f"Bearer {self.access_token}"}
    
    def get_me(self):
        response = requests.get(
            f"{self.base_url}/api/auth/me",
            headers=self.get_headers()
        )
        return response.json()
    
    def save_user_info(self, user_id, field_name, field_value, category=None):
        response = requests.post(
            f"{self.base_url}/api/users/{user_id}/info",
            headers=self.get_headers(),
            json={
                "field_name": field_name,
                "field_value": field_value,
                "category": category
            }
        )
        return response.json()
    
    def upload_form(self, file_path):
        with open(file_path, "rb") as f:
            response = requests.post(
                f"{self.base_url}/api/fill-form",
                headers=self.get_headers(),
                files={"file": f}
            )
        return response.content  # Returns image bytes

# Usage
client = SupaformClient()

# Sign up
result = client.signup("user@example.com", "password123", "John Doe")
print(f"User ID: {result['user']['id']}")

# Save user info
client.save_user_info(
    result['user']['id'],
    "first_name",
    "John",
    "personal"
)

# Upload and process form
filled_form = client.upload_form("form.pdf")
with open("filled_form.png", "wb") as f:
    f.write(filled_form)
```

## 🔒 Security Best Practices

### 1. Token Storage

**Client-Side:**
- Use `localStorage` or `sessionStorage` for web apps
- Use secure storage (Keychain, KeyStore) for mobile apps
- Never store tokens in cookies without `httpOnly` flag

**Server-Side:**
- Tokens are validated on every request
- Expired tokens are rejected
- Use refresh tokens to get new access tokens

### 2. Password Requirements

Supabase enforces:
- Minimum 6 characters (configurable)
- Consider adding client-side validation for stronger passwords

### 3. Token Expiration

- Access tokens expire after 1 hour (default)
- Refresh tokens expire after 30 days (default)
- Configure in Supabase Dashboard > Authentication > Settings

### 4. CORS Configuration

For production, update CORS in `main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)
```

## 🧪 Testing

### Manual Testing

```bash
# 1. Start server
uvicorn main:app --reload

# 2. Run auth tests
python test_auth.py
```

### Testing with cURL

```bash
# Sign up
TOKEN=$(curl -X POST "http://localhost:8000/api/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"test123","name":"Test User"}' \
  | jq -r '.session.access_token')

# Get current user
curl -X GET "http://localhost:8000/api/auth/me" \
  -H "Authorization: Bearer $TOKEN"

# Save user info
curl -X POST "http://localhost:8000/api/users/USER_ID/info" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"field_name":"first_name","field_value":"Test"}'
```

## 🐛 Troubleshooting

### "Invalid credentials" error
- Check email and password are correct
- Verify user exists in Supabase Dashboard > Authentication > Users

### "Authentication required" error
- Ensure Authorization header is included
- Check token format: `Bearer YOUR_TOKEN_HERE`
- Verify token hasn't expired

### "Access denied" error (403)
- User is trying to access another user's data
- Check user_id matches authenticated user's ID

### Token expired
- Use the refresh token endpoint to get a new access token
- Implement automatic token refresh in your client

### Email not being sent
- Check Supabase email settings
- Verify email provider is configured
- Check spam folder

## 📚 API Reference

See `AUTH_API.md` for complete API documentation with all auth endpoints.

## 🔄 Migration from Unauthenticated

If you have existing code without auth:

**Before:**
```python
response = requests.get("http://localhost:8000/api/users/123/info")
```

**After:**
```python
response = requests.get(
    "http://localhost:8000/api/users/123/info",
    headers={"Authorization": f"Bearer {access_token}"}
)
```

## ⚙️ Configuration

### Environment Variables

Your `.env` file should have:
```env
SUPABASE_URL=https://egaecwmrxribupglbgdp.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
```

### Token Lifetime

Configure in Supabase Dashboard > Authentication > Settings:
- JWT Expiry: Default 3600 seconds (1 hour)
- Refresh Token Lifetime: Default 2592000 seconds (30 days)

---

**Need Help?** Check the troubleshooting section or refer to the [Supabase Auth Documentation](https://supabase.com/docs/guides/auth).


