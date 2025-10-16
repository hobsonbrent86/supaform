# 🔐 Authentication Quick Start

Ultra-fast guide to get Supabase Auth working in 5 minutes.

## Step 1: Run the Auth Migration

**Go to:** https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/sql

**Copy & Paste:** The entire content from `migrations/002_enable_supabase_auth.sql`

**Click:** "Run"

That's it! Auth is now enabled.

## Step 2: Test It

```bash
# Start server
uvicorn main:app --reload

# In another terminal, run tests
python test_auth.py
```

You should see all tests pass!

## Step 3: Use It

### Sign Up a User

```bash
curl -X POST "http://localhost:8000/api/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "password123",
    "name": "John Doe"
  }'
```

**Save the `access_token` from the response!**

### Make Authenticated Requests

```bash
# Replace YOUR_TOKEN with the access_token from signup
curl -X GET "http://localhost:8000/api/auth/me" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## That's It!

You now have:
- ✅ User signup and login
- ✅ JWT token authentication
- ✅ Protected API endpoints
- ✅ Automatic data isolation per user

## All Auth Endpoints

```bash
# Sign up
POST /api/auth/signup
  {"email": "...", "password": "...", "name": "..."}

# Sign in
POST /api/auth/signin
  {"email": "...", "password": "..."}

# Get current user
GET /api/auth/me
  Header: Authorization: Bearer TOKEN

# Sign out
POST /api/auth/signout
  Header: Authorization: Bearer TOKEN

# Refresh token
POST /api/auth/refresh
  {"refresh_token": "..."}

# Reset password
POST /api/auth/reset-password
  {"email": "..."}
```

## Protected Endpoints

All these now require `Authorization: Bearer TOKEN` header:

- `GET /api/users/{user_id}`
- `POST /api/users/{user_id}/info`
- `GET /api/users/{user_id}/info`
- `GET /api/users/{user_id}/info/dict`
- `POST /api/users/{user_id}/forms`
- `GET /api/users/{user_id}/forms`
- `GET /api/forms/{form_id}`
- `DELETE /api/forms/{form_id}`

## JavaScript Example

```javascript
// 1. Sign up
const response = await fetch('http://localhost:8000/api/auth/signup', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'user@example.com',
    password: 'password123',
    name: 'John Doe'
  })
});
const { session } = await response.json();
localStorage.setItem('token', session.access_token);

// 2. Use token for requests
const token = localStorage.getItem('token');
const userResponse = await fetch('http://localhost:8000/api/auth/me', {
  headers: { 'Authorization': `Bearer ${token}` }
});
const user = await userResponse.json();
```

## Python Example

```python
import requests

# Sign up
response = requests.post('http://localhost:8000/api/auth/signup', json={
    'email': 'user@example.com',
    'password': 'password123',
    'name': 'John Doe'
})
token = response.json()['session']['access_token']

# Use token
headers = {'Authorization': f'Bearer {token}'}
user = requests.get('http://localhost:8000/api/auth/me', headers=headers).json()
```

## Troubleshooting

### "Could not find the table 'public.users'"
Run migration 001 first: `migrations/001_create_tables.sql`

### "Invalid credentials"
- Check email/password are correct
- User must exist (sign up first)

### "Authentication required"
- Include Authorization header
- Format: `Authorization: Bearer YOUR_TOKEN`

### "Access denied" (403)
- You're trying to access another user's data
- Users can only access their own data

## Need More Details?

- **Full Guide:** `AUTH_SETUP.md`
- **API Docs:** `API_DOCUMENTATION.md`
- **Security:** See "Security Best Practices" in `AUTH_SETUP.md`

---

**Done!** Your app now has enterprise-grade authentication. 🎉


