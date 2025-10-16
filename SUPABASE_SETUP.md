# Supabase Database Setup

This guide will help you set up the Supabase database for the Supaform application.

## Quick Start

### 1. Prerequisites
- A Supabase account and project
- The credentials already configured in your `.env` file

### 2. Create the Database Tables

You need to create three tables: `users`, `forms`, and `user_info`.

**Option A: Using Supabase Dashboard (Recommended)**

1. Go to [Supabase Dashboard](https://supabase.com/dashboard)
2. Select your project (egaecwmrxribupglbgdp)
3. Click on "SQL Editor" in the left sidebar
4. Click "New Query"
5. Copy the entire content from `migrations/001_create_tables.sql`
6. Paste it into the SQL editor
7. Click "Run" or press `Cmd+Enter` (Mac) / `Ctrl+Enter` (Windows)
8. You should see a success message

**Option B: Using Supabase CLI**

If you have the Supabase CLI installed:

```bash
supabase db push --db-url "postgresql://postgres:[YOUR-PASSWORD]@db.egaecwmrxribupglbgdp.supabase.co:5432/postgres" < migrations/001_create_tables.sql
```

### 3. Verify the Setup

Run the verification script:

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

## Database Schema

### Users Table
Stores user account information.

```sql
users (
  id UUID PRIMARY KEY,
  email TEXT UNIQUE NOT NULL,
  name TEXT,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
)
```

### Forms Table
Stores form submissions and their data.

```sql
forms (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  form_name TEXT NOT NULL,
  form_data JSONB NOT NULL,
  original_file_url TEXT,
  filled_file_url TEXT,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
)
```

### User Info Table
Stores user profile information as key-value pairs for auto-filling forms.

```sql
user_info (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  field_name TEXT NOT NULL,
  field_value TEXT NOT NULL,
  category TEXT,
  created_at TIMESTAMP,
  updated_at TIMESTAMP,
  UNIQUE(user_id, field_name)
)
```

## Security Features

The database includes:
- **Row Level Security (RLS)** - Users can only access their own data
- **Automatic timestamps** - `created_at` and `updated_at` are managed automatically
- **Referential integrity** - Foreign key constraints ensure data consistency

## Using the Database in Your Code

The `database.py` file provides a `Database` class with helper methods:

```python
from database import db

# Create a user
user = await db.create_user(email="user@example.com", name="John Doe")

# Create a form
form = await db.create_form(
    user_id=user["id"],
    form_name="Contact Form",
    form_data={"first_name": "John", "last_name": "Doe"}
)

# Save user info
await db.create_user_info(
    user_id=user["id"],
    field_name="first_name",
    field_value="John",
    category="personal"
)

# Get user info as a dictionary (useful for auto-filling forms)
user_data = await db.get_user_info_as_dict(user["id"])
# Returns: {"first_name": "John", ...}
```

## Troubleshooting

### Connection Issues

If you get connection errors, verify:
1. Your `.env` file has the correct credentials
2. Your Supabase project is active
3. The service role key has the necessary permissions

### Table Not Found

If tables don't exist:
1. Run the migration SQL in the Supabase dashboard
2. Check the Table Editor to verify tables were created
3. Run `python verify_database.py` to confirm

### Permission Denied

If you get permission errors:
- Make sure you're using the `SUPABASE_SERVICE_ROLE_KEY` for backend operations
- The `SUPABASE_ANON_KEY` has limited permissions due to RLS policies

## Need Help?

Check the Supabase documentation:
- [Database Guide](https://supabase.com/docs/guides/database)
- [Row Level Security](https://supabase.com/docs/guides/auth/row-level-security)
- [Python Client](https://supabase.com/docs/reference/python/introduction)


