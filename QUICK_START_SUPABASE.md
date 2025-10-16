# 🚀 Quick Start - Supabase Integration

## Step 1: Create Database Tables (REQUIRED)

### Go to Supabase SQL Editor

**Direct Link:** https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/sql

### Run This SQL

Click "New Query" and paste this:

```sql
-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    name TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create forms table
CREATE TABLE IF NOT EXISTS forms (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    form_name TEXT NOT NULL,
    form_data JSONB NOT NULL,
    original_file_url TEXT,
    filled_file_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create user_info table
CREATE TABLE IF NOT EXISTS user_info (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    field_name TEXT NOT NULL,
    field_value TEXT NOT NULL,
    category TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(user_id, field_name)
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_forms_user_id ON forms(user_id);
CREATE INDEX IF NOT EXISTS idx_user_info_user_id ON user_info(user_id);
CREATE INDEX IF NOT EXISTS idx_user_info_field_name ON user_info(field_name);
CREATE INDEX IF NOT EXISTS idx_user_info_category ON user_info(category);

-- Create trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_forms_updated_at BEFORE UPDATE ON forms
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_user_info_updated_at BEFORE UPDATE ON user_info
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Enable RLS
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE forms ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_info ENABLE ROW LEVEL SECURITY;

-- Create policies
CREATE POLICY "Users can view their own data" ON users
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update their own data" ON users
    FOR UPDATE USING (auth.uid() = id);

CREATE POLICY "Users can view their own forms" ON forms
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own forms" ON forms
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own forms" ON forms
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own forms" ON forms
    FOR DELETE USING (auth.uid() = user_id);

CREATE POLICY "Users can view their own info" ON user_info
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own info" ON user_info
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own info" ON user_info
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own info" ON user_info
    FOR DELETE USING (auth.uid() = user_id);
```

**Click "Run"** or press `Cmd+Enter` (Mac) / `Ctrl+Enter` (Windows)

---

## Step 2: Verify Setup

```bash
cd /Users/brenthobson/Documents/GitHub/wytebox.ai/supaform
source .venv/bin/activate
python verify_database.py
```

You should see:
```
✅ Successfully connected to Supabase!
✅ Table 'users' exists and is accessible
✅ Table 'forms' exists and is accessible
✅ Table 'user_info' exists and is accessible
```

---

## Step 3: Start the Server

```bash
uvicorn main:app --reload
```

Server will run at: http://localhost:8000

---

## Step 4: Test the API

Open a new terminal:

```bash
cd /Users/brenthobson/Documents/GitHub/wytebox.ai/supaform
source .venv/bin/activate
python test_api.py
```

---

## 🎉 That's It!

Your Supabase integration is ready to use!

### Try it out:

1. **Web Interface:** http://localhost:8000
2. **API Docs:** http://localhost:8000/docs
3. **Supabase Dashboard:** https://supabase.com/dashboard/project/egaecwmrxribupglbgdp

### Quick API Test:

```bash
# Create a user
curl -X POST "http://localhost:8000/api/users" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","name":"Test User"}'

# Save user info
curl -X POST "http://localhost:8000/api/users/USER_ID_HERE/info" \
  -H "Content-Type: application/json" \
  -d '{"field_name":"first_name","field_value":"John"}'

# Upload and process a form
curl -X POST "http://localhost:8000/api/fill-form" \
  -F "file=@test_membership_form.png" \
  -F "user_id=USER_ID_HERE" \
  -o filled_form.png
```

---

## 📚 More Information

- **Complete API Reference:** `API_DOCUMENTATION.md`
- **Detailed Setup Guide:** `SUPABASE_SETUP.md`
- **User Guide:** `README_SUPABASE.md`
- **Setup Summary:** `SETUP_SUMMARY.md`

---

## 🆘 Having Issues?

### Tables not created?
- Go to Supabase SQL Editor and run the SQL above
- Check Table Editor to verify tables exist

### Connection error?
- Check `.env` file has correct credentials
- Verify Supabase project is active

### Import errors?
```bash
pip install -r requirements.txt
```

---

**Need Help?** Check `SUPABASE_SETUP.md` for detailed troubleshooting.


