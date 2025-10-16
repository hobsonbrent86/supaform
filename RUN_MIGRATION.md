# 🚀 How to Run Template Migration (Step by Step)

## The Easy Way - Supabase Dashboard

### Step 1: Open the SQL File
```bash
# Open migrations/006_create_templates_tables.sql in your editor
# Or just read it from here
```

### Step 2: Go to Supabase Dashboard
1. Open https://app.supabase.com
2. Select your project
3. Click **SQL Editor** in left sidebar
4. Click **New query**

### Step 3: Copy the SQL (NOT the comments!)

**COPY THIS (starts at line 1 of 006_create_templates_tables.sql):**
```sql
-- ============================================
-- TEMPLATE SYSTEM TABLES
-- Migration 006: Store templates in database
-- ============================================

-- 1. TEMPLATES TABLE
...
```

**DON'T COPY THIS (bash comments):**
```bash
# In Supabase Dashboard → SQL Editor  ← DON'T COPY THIS
# Paste contents of...                ← DON'T COPY THIS
```

### Step 4: Paste & Run
1. Paste the SQL into the editor
2. Click **Run** (or press Ctrl+Enter / Cmd+Enter)
3. Wait for "Success"

### Step 5: Verify
You should see:
```
✓ Success
Tables created:
- templates
- template_versions
- template_usage
- template_feedback
- form_submissions
```

---

## Quick Test

After running the migration, test it:

```sql
-- Run this in SQL Editor to verify tables exist:
SELECT 
    table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
    AND table_name LIKE 'template%';

-- Should return:
-- templates
-- template_versions  
-- template_usage
-- template_feedback
```

---

## Common Errors

### Error: "already exists"
**Cause:** Tables already created  
**Fix:** Skip to next step (migrate data)

### Error: "syntax error at or near #"
**Cause:** You pasted bash comments instead of SQL  
**Fix:** Only paste the SQL file contents (starts with `--)

### Error: "permission denied"
**Cause:** Not enough permissions  
**Fix:** Make sure you're project admin

---

## Next: Migrate Templates

After tables are created, run:
```bash
python migrate_templates_to_db.py
```

This will move your JSON templates to the database.

---

## Visual Guide

```
┌─────────────────────────────────────┐
│  1. Open Supabase Dashboard         │
│     https://app.supabase.com        │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│  2. Click SQL Editor (left sidebar) │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│  3. Click "New query"               │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│  4. Open 006_create_templates_...   │
│     Copy ENTIRE file contents       │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│  5. Paste into SQL Editor           │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│  6. Click "Run" button              │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│  ✅ Success! Tables created         │
└─────────────────────────────────────┘
```

---

## That's It!

Once you see "Success", you're done with the SQL part.

Next step: Run the Python migration script.

