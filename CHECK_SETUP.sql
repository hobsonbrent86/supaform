-- Run this first to check your database setup
-- Copy and run in Supabase SQL Editor

-- Check if tables exist
SELECT 
    table_name,
    table_type
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name IN ('users', 'forms', 'user_info')
ORDER BY table_name;

-- This should return 3 rows. If it returns 0 rows, migration 001 wasn't run!


