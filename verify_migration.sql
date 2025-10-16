-- Verify template tables were created successfully

-- 1. Check all tables exist
SELECT 
    table_name,
    pg_size_pretty(pg_total_relation_size(quote_ident(table_name)::regclass)) as size
FROM information_schema.tables 
WHERE table_schema = 'public' 
    AND table_name IN ('templates', 'template_versions', 'template_usage', 'template_feedback', 'form_submissions')
ORDER BY table_name;

-- 2. Check templates table structure
SELECT 
    column_name, 
    data_type, 
    is_nullable
FROM information_schema.columns
WHERE table_name = 'templates'
ORDER BY ordinal_position;

-- 3. Check if helper functions exist
SELECT 
    routine_name,
    routine_type
FROM information_schema.routines
WHERE routine_schema = 'public'
    AND routine_name IN (
        'get_template_by_form_id',
        'get_template_stats',
        'record_template_usage',
        'get_popular_templates',
        'import_template_from_json'
    )
ORDER BY routine_name;

-- 4. Check RLS policies
SELECT 
    tablename,
    policyname,
    permissive,
    roles,
    cmd
FROM pg_policies
WHERE tablename IN ('templates', 'template_versions', 'template_usage', 'template_feedback', 'form_submissions')
ORDER BY tablename, policyname;

