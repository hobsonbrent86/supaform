# Supaform with Supabase Integration

🚀 AI-powered form filling application with Supabase database backend

## 🎯 Overview

Supaform uses Google Cloud Document AI to detect and fill form fields automatically. User data is stored in Supabase for persistent storage and easy form auto-filling.

### Features

- ✅ AI-powered form field detection using Google Document AI
- ✅ Automatic form filling with test data
- ✅ User management with Supabase
- ✅ Store user information for auto-filling forms
- ✅ Track form submissions and history
- ✅ RESTful API with comprehensive endpoints
- ✅ Support for PDF and image formats

## 📋 Prerequisites

1. **Python 3.8+**
2. **Google Cloud Account** with Document AI enabled
3. **Supabase Account** with a project created

## 🚀 Quick Start

### 1. Clone and Install Dependencies

```bash
cd supaform
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Set Up Environment Variables

Your `.env` file is already configured with:
- Google Cloud Document AI credentials
- Supabase connection details

### 3. Create Database Tables

**IMPORTANT:** You need to create the database tables in Supabase.

#### Option A: Using Supabase Dashboard (Recommended)

1. Go to: https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/sql
2. Click "New Query"
3. Copy the entire content from `migrations/001_create_tables.sql`
4. Paste it into the SQL editor
5. Click "Run" (or press `Cmd+Enter` on Mac / `Ctrl+Enter` on Windows)
6. You should see "Success. No rows returned"

#### Option B: Using Supabase CLI

```bash
# Install Supabase CLI if you haven't
npm install -g supabase

# Run the migration
supabase db push
```

### 4. Verify Database Setup

```bash
python verify_database.py
```

You should see:
```
✅ Successfully connected to Supabase!
✅ Table 'users' exists and is accessible
✅ Table 'forms' exists and is accessible
✅ Table 'user_info' exists and is accessible
```

### 5. Start the Server

```bash
uvicorn main:app --reload
```

The API will be available at: http://localhost:8000

### 6. Test the API

```bash
# In a new terminal
python test_api.py
```

Or visit http://localhost:8000 to use the web interface.

## 📊 Database Schema

### Tables

#### **users**
Stores user account information.

```sql
- id: UUID (Primary Key)
- email: TEXT (Unique)
- name: TEXT
- created_at: TIMESTAMP
- updated_at: TIMESTAMP
```

#### **forms**
Stores form submissions and their data.

```sql
- id: UUID (Primary Key)
- user_id: UUID (Foreign Key -> users.id)
- form_name: TEXT
- form_data: JSONB
- original_file_url: TEXT
- filled_file_url: TEXT
- created_at: TIMESTAMP
- updated_at: TIMESTAMP
```

#### **user_info**
Stores user profile information as key-value pairs for auto-filling forms.

```sql
- id: UUID (Primary Key)
- user_id: UUID (Foreign Key -> users.id)
- field_name: TEXT
- field_value: TEXT
- category: TEXT
- created_at: TIMESTAMP
- updated_at: TIMESTAMP
- UNIQUE(user_id, field_name)
```

## 🔌 API Endpoints

See [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for complete API documentation.

### Quick Reference

**Users:**
- `POST /api/users` - Create user
- `GET /api/users/{user_id}` - Get user
- `GET /api/users/email/{email}` - Get user by email

**User Info:**
- `POST /api/users/{user_id}/info` - Create/update user info
- `GET /api/users/{user_id}/info` - Get all user info
- `GET /api/users/{user_id}/info/dict` - Get user info as dictionary

**Forms:**
- `POST /api/users/{user_id}/forms` - Create form
- `GET /api/users/{user_id}/forms` - Get user's forms
- `GET /api/forms/{form_id}` - Get specific form
- `DELETE /api/forms/{form_id}` - Delete form

**AI Processing:**
- `POST /api/fill-form` - Process and fill a form

## 💡 Usage Examples

### Create a User and Save Info

```python
import requests

# Create user
response = requests.post("http://localhost:8000/api/users", json={
    "email": "john@example.com",
    "name": "John Doe"
})
user = response.json()["user"]
user_id = user["id"]

# Save user info
user_data = [
    {"field_name": "first_name", "field_value": "John", "category": "personal"},
    {"field_name": "last_name", "field_value": "Doe", "category": "personal"},
    {"field_name": "email", "field_value": "john@example.com", "category": "contact"},
]

for info in user_data:
    requests.post(f"http://localhost:8000/api/users/{user_id}/info", json=info)
```

### Process a Form

```python
# Upload and process a form
with open("form.pdf", "rb") as f:
    files = {"file": f}
    data = {"user_id": user_id}  # Optional: saves to database
    response = requests.post("http://localhost:8000/api/fill-form", 
                           files=files, data=data)
    
    # Save filled form
    with open("filled_form.png", "wb") as out:
        out.write(response.content)
```

### Get User's Form History

```python
response = requests.get(f"http://localhost:8000/api/users/{user_id}/forms")
forms = response.json()["forms"]

for form in forms:
    print(f"Form: {form['form_name']}")
    print(f"  Data: {form['form_data']}")
    print(f"  Created: {form['created_at']}")
```

## 🔒 Security Features

The database includes:

- **Row Level Security (RLS)** - Users can only access their own data
- **Automatic timestamps** - `created_at` and `updated_at` managed automatically
- **Referential integrity** - Foreign key constraints ensure data consistency
- **Email validation** - Using Pydantic models
- **CORS protection** - Configure for production

## 📁 Project Structure

```
supaform/
├── main.py                      # FastAPI application with API endpoints
├── database.py                  # Supabase database helper functions
├── advanced_form_detector.py    # AI form detection logic
├── migrations/                  # Database migrations
│   └── 001_create_tables.sql   # Initial schema
├── static/                      # Web interface
│   ├── index.html
│   └── script.js
├── .env                         # Environment variables (not in git)
├── requirements.txt             # Python dependencies
├── verify_database.py           # Database connection test
├── test_api.py                  # API testing script
├── SUPABASE_SETUP.md           # Detailed Supabase setup guide
├── API_DOCUMENTATION.md         # Complete API documentation
└── README_SUPABASE.md          # This file
```

## 🛠️ Development

### Running Tests

```bash
# Test database connection
python verify_database.py

# Test API endpoints (requires server running)
python test_api.py

# Test form detection
python test_form_detection.py
```

### Adding New Fields

To add new user info fields, simply use the API:

```python
requests.post(f"http://localhost:8000/api/users/{user_id}/info", json={
    "field_name": "company",
    "field_value": "Acme Corp",
    "category": "work"
})
```

## 🐛 Troubleshooting

### Tables Not Found

**Problem:** `verify_database.py` shows tables don't exist

**Solution:**
1. Go to your Supabase SQL Editor
2. Run the migration from `migrations/001_create_tables.sql`
3. Verify in Table Editor that tables were created

### Connection Error

**Problem:** Cannot connect to Supabase

**Solution:**
1. Check `.env` file has correct credentials
2. Verify your Supabase project is active
3. Check network connection
4. Test connection: `python verify_database.py`

### Permission Denied

**Problem:** RLS policy prevents access

**Solution:**
- Backend uses `SUPABASE_SERVICE_ROLE_KEY` which bypasses RLS
- Client apps should use `SUPABASE_ANON_KEY` with proper auth

### Import Errors

**Problem:** Module not found errors

**Solution:**
```bash
pip install -r requirements.txt
```

## 🚢 Production Deployment

### Before deploying to production:

1. **Update CORS settings** in `main.py`:
```python
allow_origins=["https://yourdomain.com"]
```

2. **Add authentication**:
   - Implement JWT tokens or OAuth
   - Use Supabase Auth
   - Validate user tokens in endpoints

3. **Enable HTTPS**:
   - Use a reverse proxy (nginx, Caddy)
   - Configure SSL certificates

4. **Set up monitoring**:
   - Log errors to a service (Sentry, LogRocket)
   - Monitor API performance
   - Track Supabase quotas

5. **Environment variables**:
   - Use secrets management (AWS Secrets Manager, etc.)
   - Never commit `.env` to git

6. **Database**:
   - Review and adjust RLS policies
   - Set up backups
   - Monitor connection pool

## 📚 Additional Resources

- [Supabase Documentation](https://supabase.com/docs)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Google Document AI](https://cloud.google.com/document-ai)
- [SUPABASE_SETUP.md](SUPABASE_SETUP.md) - Detailed database setup
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md) - Complete API reference

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📝 License

[Add your license here]

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section
2. Review [SUPABASE_SETUP.md](SUPABASE_SETUP.md)
3. Check [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
4. Open an issue on GitHub

---

**Made with ❤️ using FastAPI, Supabase, and Google Cloud AI**


