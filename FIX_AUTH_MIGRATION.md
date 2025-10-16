# Fix Auth Migration Error

## Problem
You got this error:
```
ERROR: 42501: must be owner of relation users
```

## Solution - Use the Simplified Migration

The error occurs because the original migration tries to drop existing policies. Use this simpler version instead:

### Step 1: Use the Simplified Migration

**Go to:** https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/sql

**Run this instead:** Copy from `migrations/002_enable_supabase_auth_simple.sql`

This simplified version:
- ✅ Only adds what's needed for auth
- ✅ Doesn't try to drop existing policies
- ✅ Uses `ON CONFLICT DO NOTHING` for safety
- ✅ Works even if run multiple times

### Step 2: Verify It Worked

Run this test query in Supabase SQL Editor:

```sql
-- Check if trigger exists
SELECT trigger_name, event_manipulation, event_object_table
FROM information_schema.triggers
WHERE trigger_name = 'on_auth_user_created';

-- Check if function exists
SELECT routine_name
FROM information_schema.routines
WHERE routine_name = 'handle_new_user';
```

You should see results for both!

### Step 3: Test Auth

```bash
# Start server
uvicorn main:app --reload

# Test (in another terminal)
python test_auth.py
```

---

## Alternative: Run Commands Separately

If the simplified version still has issues, run these commands **one at a time** in the SQL Editor:

### Command 1: Create Function
```sql
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.users (id, email, name, created_at, updated_at)
  VALUES (
    NEW.id,
    NEW.email,
    COALESCE(NEW.raw_user_meta_data->>'name', NULL),
    NOW(),
    NOW()
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
```

### Command 2: Create Trigger
```sql
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
```

### Command 3: Grant Permissions
```sql
GRANT USAGE ON SCHEMA auth TO postgres, anon, authenticated, service_role;
GRANT SELECT ON auth.users TO postgres, authenticated, service_role;
```

---

## Why This Error Happened

The original migration tried to drop and recreate RLS policies, which requires table ownership. The policies from migration 001 are already fine for auth - we just need to add the trigger.

---

## Verify Everything Works

After running the migration, test with:

```bash
python test_auth.py
```

You should see all tests pass! ✅

---

## Still Having Issues?

### Check if migration 001 was run:
```sql
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name IN ('users', 'forms', 'user_info');
```

You should see all 3 tables.

### Check if RLS is enabled:
```sql
SELECT tablename, rowsecurity
FROM pg_tables
WHERE schemaname = 'public'
AND tablename IN ('users', 'forms', 'user_info');
```

All should have `rowsecurity = true`.

---

## Need Help?

If you're still stuck:
1. Verify migration 001 was run successfully
2. Check you're using the Supabase SQL Editor (not API)
3. Make sure you're in the correct project
4. Try running the commands one at a time (see above)

**Status:** This simplified version should work! 🎉


