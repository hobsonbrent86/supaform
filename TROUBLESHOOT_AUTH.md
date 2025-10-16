# Troubleshoot Auth Setup Error

## 🔍 Diagnose the Problem

The error "must be owner of relation users" means one of:
1. The `users` table doesn't exist yet
2. You're not using the SQL Editor correctly
3. There's a Supabase project permissions issue

Let's figure out which one!

---

## Step 1: Check if Tables Exist

**Go to:** https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/sql

**Run this:**
```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name IN ('users', 'forms', 'user_info');
```

### Result A: You see 3 tables (users, forms, user_info)
✅ Tables exist! Go to Step 2.

### Result B: You see 0 tables
❌ Migration 001 wasn't run. **Do this:**

1. Go to: https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/sql
2. Click "New query" (make sure you're in SQL Editor, not API)
3. Copy ALL content from `migrations/001_create_tables.sql`
4. Paste and click "Run"
5. Wait for "Success. No rows returned"
6. Then come back and do Step 2

---

## Step 2: Run Auth Setup (Minimal Version)

Once tables exist, run this **minimal auth setup**:

```sql
-- Just the essentials for auth
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER 
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
  INSERT INTO public.users (id, email, name)
  VALUES (NEW.id, NEW.email, NEW.raw_user_meta_data->>'name')
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;

CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
```

---

## Step 3: Verify It Worked

Run this to check:
```sql
SELECT routine_name, routine_type
FROM information_schema.routines
WHERE routine_schema = 'public'
AND routine_name = 'handle_new_user';
```

You should see `handle_new_user` as a function!

---

## Step 4: Test Auth

```bash
# Terminal 1: Start server
uvicorn main:app --reload

# Terminal 2: Test
python test_auth.py
```

---

## Alternative: Check Your Supabase Setup

If you're still getting errors, there might be a project setup issue.

### Check 1: Are you in the right project?
- Project ID should be: `egaecwmrxribupglbgdp`
- Check the URL when you're in SQL Editor

### Check 2: Are you using SQL Editor?
- **Correct:** Dashboard > SQL Editor > New Query
- **Wrong:** API Routes, Database settings, etc.

### Check 3: Check your role
Run this:
```sql
SELECT current_user, session_user;
```

You should see `postgres` or `authenticator`.

---

## Quick Fix: Run Migrations Via Supabase Dashboard

Instead of SQL Editor, try this:

1. Go to: https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/database/tables
2. Click on "Table Editor" (left sidebar)
3. Look for these tables: `users`, `forms`, `user_info`

### If tables DON'T exist:
1. Go to SQL Editor
2. Make sure you're clicking "New Query" button
3. Paste `001_create_tables.sql` content
4. Click Run
5. Wait for success
6. Refresh table list

### If tables DO exist:
1. Go to SQL Editor
2. Run just the trigger creation (see Step 2 above)

---

## Ultra Simple Test

Try running this single command to test permissions:

```sql
SELECT * FROM public.users LIMIT 1;
```

### If this works:
Your tables exist and you have permissions. The issue is with the function creation.

### If this fails:
Tables don't exist or there's a project setup issue.

---

## Nuclear Option: Fresh Start

If nothing works, let's start fresh:

### 1. Drop existing tables (if they exist):
```sql
DROP TABLE IF EXISTS user_info CASCADE;
DROP TABLE IF EXISTS forms CASCADE;
DROP TABLE IF EXISTS users CASCADE;
```

### 2. Run migration 001:
Copy and run ALL of `migrations/001_create_tables.sql`

### 3. Run this minimal auth:
```sql
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.users (id, email, name)
  VALUES (NEW.id, NEW.email, NEW.raw_user_meta_data->>'name');
  RETURN NEW;
EXCEPTION WHEN OTHERS THEN
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
```

---

## Need More Help?

If you're still stuck, tell me:
1. What do you see when you run the "Check if Tables Exist" query?
2. Are you definitely in the SQL Editor (not API or other page)?
3. What's the exact URL you're on when running the query?

I'll help you figure it out!


