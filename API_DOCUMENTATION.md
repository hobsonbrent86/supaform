# Supaform API Documentation

Complete API documentation for the Supaform application with Supabase backend.

## Base URL

```
http://localhost:8000
```

## API Endpoints

### 👤 User Management

#### Create User
Create a new user account.

**Endpoint:** `POST /api/users`

**Request Body:**
```json
{
  "email": "user@example.com",
  "name": "John Doe"  // optional
}
```

**Response:**
```json
{
  "message": "User created successfully",
  "user": {
    "id": "uuid-here",
    "email": "user@example.com",
    "name": "John Doe",
    "created_at": "2025-10-14T...",
    "updated_at": "2025-10-14T..."
  }
}
```

#### Get User by ID
Retrieve user information by user ID.

**Endpoint:** `GET /api/users/{user_id}`

**Response:**
```json
{
  "id": "uuid-here",
  "email": "user@example.com",
  "name": "John Doe",
  "created_at": "2025-10-14T...",
  "updated_at": "2025-10-14T..."
}
```

#### Get User by Email
Retrieve user information by email address.

**Endpoint:** `GET /api/users/email/{email}`

**Example:** `GET /api/users/email/user@example.com`

**Response:** Same as Get User by ID

---

### 📝 User Information Management

User information is stored as key-value pairs that can be used to auto-fill forms.

#### Create/Update User Info
Create or update a user information field (upsert operation).

**Endpoint:** `POST /api/users/{user_id}/info`

**Request Body:**
```json
{
  "field_name": "first_name",
  "field_value": "John",
  "category": "personal"  // optional
}
```

**Response:**
```json
{
  "message": "User info saved successfully",
  "info": {
    "id": "uuid-here",
    "user_id": "user-uuid",
    "field_name": "first_name",
    "field_value": "John",
    "category": "personal",
    "created_at": "2025-10-14T...",
    "updated_at": "2025-10-14T..."
  }
}
```

**Common Field Names:**
- `first_name`, `last_name`
- `email`, `phone`
- `address`, `city`, `state`, `zip_code`
- `date_of_birth`
- `company`, `position`

#### Get User Info
Retrieve all user information fields.

**Endpoint:** `GET /api/users/{user_id}/info`

**Query Parameters:**
- `category` (optional): Filter by category

**Response:**
```json
{
  "user_id": "user-uuid",
  "info": [
    {
      "id": "uuid-1",
      "field_name": "first_name",
      "field_value": "John",
      "category": "personal",
      ...
    },
    {
      "id": "uuid-2",
      "field_name": "email",
      "field_value": "john@example.com",
      "category": "contact",
      ...
    }
  ]
}
```

#### Get User Info as Dictionary
Get user info in a simple key-value format, perfect for form filling.

**Endpoint:** `GET /api/users/{user_id}/info/dict`

**Response:**
```json
{
  "user_id": "user-uuid",
  "data": {
    "first_name": "John",
    "last_name": "Doe",
    "email": "john@example.com",
    "phone": "555-1234",
    "address": "123 Main St"
  }
}
```

---

### 📄 Form Management

#### Create Form
Save a form submission to the database.

**Endpoint:** `POST /api/users/{user_id}/forms`

**Request Body:**
```json
{
  "form_name": "Contact Form",
  "form_data": {
    "first_name": "John",
    "last_name": "Doe",
    "email": "john@example.com"
  },
  "original_file_url": "https://...",  // optional
  "filled_file_url": "https://..."      // optional
}
```

**Response:**
```json
{
  "message": "Form created successfully",
  "form": {
    "id": "form-uuid",
    "user_id": "user-uuid",
    "form_name": "Contact Form",
    "form_data": {...},
    "original_file_url": null,
    "filled_file_url": null,
    "created_at": "2025-10-14T...",
    "updated_at": "2025-10-14T..."
  }
}
```

#### Get User Forms
Retrieve all forms submitted by a user.

**Endpoint:** `GET /api/users/{user_id}/forms`

**Response:**
```json
{
  "user_id": "user-uuid",
  "forms": [
    {
      "id": "form-uuid-1",
      "form_name": "Contact Form",
      "form_data": {...},
      ...
    },
    {
      "id": "form-uuid-2",
      "form_name": "Membership Form",
      "form_data": {...},
      ...
    }
  ]
}
```

#### Get Form by ID
Retrieve a specific form.

**Endpoint:** `GET /api/forms/{form_id}`

**Response:**
```json
{
  "id": "form-uuid",
  "user_id": "user-uuid",
  "form_name": "Contact Form",
  "form_data": {...},
  "original_file_url": null,
  "filled_file_url": null,
  "created_at": "2025-10-14T...",
  "updated_at": "2025-10-14T..."
}
```

#### Delete Form
Delete a form record.

**Endpoint:** `DELETE /api/forms/{form_id}`

**Response:**
```json
{
  "message": "Form deleted successfully"
}
```

---

### 🤖 AI Form Processing

#### Fill Form
Process a form using AI and optionally save to database.

**Endpoint:** `POST /api/fill-form`

**Content-Type:** `multipart/form-data`

**Form Parameters:**
- `file`: The form image/PDF file (required)
- `user_id`: User ID to save form data (optional)

**Example using curl:**
```bash
curl -X POST "http://localhost:8000/api/fill-form" \
  -F "file=@form.pdf" \
  -F "user_id=user-uuid-here"
```

**Example using JavaScript:**
```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);
formData.append('user_id', 'user-uuid-here');

const response = await fetch('http://localhost:8000/api/fill-form', {
  method: 'POST',
  body: formData
});

// Response is the filled form image (PNG)
const blob = await response.blob();
const imageUrl = URL.createObjectURL(blob);
```

**Response:** PNG image of the filled form

**Behavior:**
1. Detects form fields using Google Document AI
2. Fills detected fields with test data
3. If `user_id` is provided, saves the form data to the database
4. Returns the filled form as an image

---

### 🐛 Debug Endpoints

#### Debug Form Processing
Get detailed information about what Document AI detects.

**Endpoint:** `POST /api/debug-form`

**Content-Type:** `multipart/form-data`

**Form Parameters:**
- `file`: The form image/PDF file

**Response:**
```json
{
  "success": true,
  "total_entities": 5,
  "entities": [
    {
      "index": 0,
      "type": "first_name",
      "confidence": 0.98,
      "mention_text": "John",
      "properties": {...}
    },
    ...
  ],
  "text": "First 500 characters of extracted text..."
}
```

---

### 🏠 Web Interface

#### Home Page
The web interface for uploading and processing forms.

**Endpoint:** `GET /`

Opens the static web interface at `static/index.html`.

---

## Usage Examples

### Complete User Workflow

```python
import requests

BASE_URL = "http://localhost:8000"

# 1. Create a user
response = requests.post(f"{BASE_URL}/api/users", json={
    "email": "john@example.com",
    "name": "John Doe"
})
user = response.json()["user"]
user_id = user["id"]

# 2. Save user information
user_info = [
    {"field_name": "first_name", "field_value": "John", "category": "personal"},
    {"field_name": "last_name", "field_value": "Doe", "category": "personal"},
    {"field_name": "email", "field_value": "john@example.com", "category": "contact"},
    {"field_name": "phone", "field_value": "555-1234", "category": "contact"},
]

for info in user_info:
    requests.post(f"{BASE_URL}/api/users/{user_id}/info", json=info)

# 3. Process a form
with open("form.pdf", "rb") as f:
    files = {"file": f}
    data = {"user_id": user_id}
    response = requests.post(f"{BASE_URL}/api/fill-form", files=files, data=data)
    
    # Save filled form
    with open("filled_form.png", "wb") as out:
        out.write(response.content)

# 4. Get user's forms
response = requests.get(f"{BASE_URL}/api/users/{user_id}/forms")
forms = response.json()["forms"]
print(f"User has {len(forms)} forms")

# 5. Get user info for future form filling
response = requests.get(f"{BASE_URL}/api/users/{user_id}/info/dict")
user_data = response.json()["data"]
print(f"User data: {user_data}")
```

---

## Error Responses

All endpoints return standard HTTP error codes:

**400 Bad Request**
```json
{
  "detail": "Invalid request parameters"
}
```

**404 Not Found**
```json
{
  "detail": "User not found"
}
```

**500 Internal Server Error**
```json
{
  "detail": "Error message here"
}
```

---

## Authentication

Currently, the API does not require authentication. In production, you should:

1. Implement user authentication (JWT tokens, OAuth, etc.)
2. Validate that users can only access their own data
3. Enable Supabase RLS policies for additional security
4. Use the `SUPABASE_ANON_KEY` for client-side requests
5. Use the `SUPABASE_SERVICE_ROLE_KEY` only on the backend

---

## CORS Configuration

The API currently allows all origins (`*`). For production, update the CORS settings in `main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Specific domains
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
```

---

## Rate Limiting

Consider implementing rate limiting for production:
- Use FastAPI rate limiting middleware
- Configure Supabase connection pooling
- Monitor Google Document AI quotas

---

## Testing

Run the API tests:

```bash
# Start the server
uvicorn main:app --reload

# In another terminal, test endpoints
python -m pytest tests/
```

Or use the provided test scripts:
```bash
python test_form_detection.py
```


