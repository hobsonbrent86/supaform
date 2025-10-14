# 🚨 Quick Fix for Auth Error

## The Error
```
ERROR: 42501: must be owner of relation users
```

## Likely Cause
The `users` table doesn't exist yet.

## Fix: Run These in Order

### Step 1: Check Tables
Go to: https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/editor

Look for these tables in the left sidebar:
- users
- forms  
- user_info

**If you DON'T see them:** Go to Step 2
**If you DO see them:** Skip to Step 3

### Step 2: Create Tables
Go to: https://supabase.com/dashboard/project/egaecwmrxribupglbgdp/sql

Click "New Query", then copy/paste ALL of:
`migrations/001_create_tables.sql`

Click "Run" and wait for success.

### Step 3: Add Auth Trigger
In the same SQL Editor, click "New Query" again, then run:

```sql
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.users (id, email, name)
  VALUES (NEW.id, NEW.email, NEW.raw_user_meta_data->>'name')
  ON CONFLICT (id) DO NOTHING;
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

### Step 4: Test
```bash
python test_auth.py
```

## Still Not Working?

Tell me what you see when you check for tables in Step 1!
