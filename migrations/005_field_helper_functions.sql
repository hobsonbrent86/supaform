-- Migration: Helper functions for field mapping
-- Created: 2025-10-14

-- Function to increment field usage count
CREATE OR REPLACE FUNCTION increment_field_usage(field_id UUID)
RETURNS void AS $$
BEGIN
    UPDATE fields
    SET usage_count = usage_count + 1,
        updated_at = NOW()
    WHERE id = field_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to get field by canonical name
CREATE OR REPLACE FUNCTION get_field_by_canonical_name(p_canonical_name TEXT)
RETURNS TABLE (
    id UUID,
    canonical_name TEXT,
    display_name TEXT,
    category TEXT,
    field_type TEXT,
    aliases TEXT[],
    description TEXT,
    confidence FLOAT,
    is_active BOOLEAN,
    usage_count INTEGER,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
) AS $$
BEGIN
    RETURN QUERY
    SELECT f.id, f.canonical_name, f.display_name, f.category, f.field_type,
           f.aliases, f.description, f.confidence, f.is_active, f.usage_count,
           f.metadata, f.created_at, f.updated_at
    FROM fields f
    WHERE f.canonical_name = p_canonical_name
    AND f.is_active = TRUE;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to search fields by alias
CREATE OR REPLACE FUNCTION search_fields_by_alias(p_alias TEXT)
RETURNS TABLE (
    id UUID,
    canonical_name TEXT,
    display_name TEXT,
    category TEXT,
    field_type TEXT,
    aliases TEXT[],
    description TEXT,
    confidence FLOAT,
    is_active BOOLEAN,
    usage_count INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT f.id, f.canonical_name, f.display_name, f.category, f.field_type,
           f.aliases, f.description, f.confidence, f.is_active, f.usage_count
    FROM fields f
    WHERE f.is_active = TRUE
    AND LOWER(p_alias) = ANY(SELECT LOWER(unnest(f.aliases)));
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to get most used fields
CREATE OR REPLACE FUNCTION get_top_fields(p_limit INTEGER DEFAULT 20)
RETURNS TABLE (
    id UUID,
    canonical_name TEXT,
    display_name TEXT,
    category TEXT,
    usage_count INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT f.id, f.canonical_name, f.display_name, f.category, f.usage_count
    FROM fields f
    WHERE f.is_active = TRUE
    ORDER BY f.usage_count DESC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to get unmapped discoveries (for review/learning)
CREATE OR REPLACE FUNCTION get_unmapped_discoveries(p_limit INTEGER DEFAULT 50)
RETURNS TABLE (
    detected_label TEXT,
    occurrence_count BIGINT,
    latest_detection TIMESTAMP WITH TIME ZONE
) AS $$
BEGIN
    RETURN QUERY
    SELECT fd.detected_label,
           COUNT(*) as occurrence_count,
           MAX(fd.created_at) as latest_detection
    FROM field_discoveries fd
    WHERE fd.mapped_field_id IS NULL
    GROUP BY fd.detected_label
    ORDER BY occurrence_count DESC, latest_detection DESC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Grant execute permissions to authenticated users
GRANT EXECUTE ON FUNCTION increment_field_usage(UUID) TO authenticated;
GRANT EXECUTE ON FUNCTION get_field_by_canonical_name(TEXT) TO authenticated;
GRANT EXECUTE ON FUNCTION search_fields_by_alias(TEXT) TO authenticated;
GRANT EXECUTE ON FUNCTION get_top_fields(INTEGER) TO authenticated;
GRANT EXECUTE ON FUNCTION get_unmapped_discoveries(INTEGER) TO authenticated;

-- Log success
DO $$
BEGIN
    RAISE NOTICE 'Field helper functions created successfully';
END $$;

