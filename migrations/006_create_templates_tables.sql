-- ============================================
-- TEMPLATE SYSTEM TABLES
-- Migration 006: Store templates in database
-- ============================================

-- 1. TEMPLATES TABLE
-- Stores template definitions
CREATE TABLE IF NOT EXISTS templates (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    form_id TEXT NOT NULL UNIQUE,
    form_name TEXT NOT NULL,
    form_version TEXT,
    
    -- Template data
    field_mappings JSONB NOT NULL DEFAULT '{}'::jsonb,
    total_fields INTEGER NOT NULL DEFAULT 0,
    mapped_fields INTEGER NOT NULL DEFAULT 0,
    coverage DECIMAL(5,2) GENERATED ALWAYS AS (
        CASE 
            WHEN total_fields > 0 THEN (mapped_fields::DECIMAL / total_fields * 100)
            ELSE 0
        END
    ) STORED,
    
    -- Metadata
    category TEXT,
    tags TEXT[] DEFAULT ARRAY[]::TEXT[],
    description TEXT,
    
    -- Status
    status TEXT NOT NULL DEFAULT 'draft',
    is_active BOOLEAN DEFAULT false,
    
    -- Source tracking
    source_url TEXT,
    pdf_hash TEXT,
    
    -- Admin tracking
    created_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    reviewed_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    approved_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    approved_at TIMESTAMPTZ,
    
    -- Constraints
    CONSTRAINT valid_status CHECK (status IN ('draft', 'review', 'approved', 'deprecated')),
    CONSTRAINT valid_coverage CHECK (coverage >= 0 AND coverage <= 100)
);

-- Indexes for templates
CREATE INDEX idx_templates_form_id ON templates(form_id);
CREATE INDEX idx_templates_status ON templates(status);
CREATE INDEX idx_templates_category ON templates(category);
CREATE INDEX idx_templates_is_active ON templates(is_active);
CREATE INDEX idx_templates_coverage ON templates(coverage);
CREATE INDEX idx_templates_created_at ON templates(created_at DESC);

-- Full text search on templates
CREATE INDEX idx_templates_search ON templates USING GIN (
    to_tsvector('english', form_name || ' ' || COALESCE(description, ''))
);

-- Trigger to update updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_templates_updated_at
    BEFORE UPDATE ON templates
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();


-- 2. TEMPLATE VERSIONS TABLE
-- Track template history
CREATE TABLE IF NOT EXISTS template_versions (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL REFERENCES templates(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL,
    
    -- Snapshot
    field_mappings JSONB NOT NULL,
    total_fields INTEGER NOT NULL,
    mapped_fields INTEGER NOT NULL,
    
    -- Change tracking
    changed_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    change_notes TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Constraints
    UNIQUE(template_id, version_number)
);

-- Indexes for versions
CREATE INDEX idx_template_versions_template_id ON template_versions(template_id);
CREATE INDEX idx_template_versions_created_at ON template_versions(created_at DESC);


-- 3. TEMPLATE USAGE TABLE
-- Track template usage for analytics
CREATE TABLE IF NOT EXISTS template_usage (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL REFERENCES templates(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Usage details
    filled_fields INTEGER,
    coverage_achieved DECIMAL(5,2),
    success BOOLEAN DEFAULT true,
    
    -- Performance
    processing_time_ms INTEGER,
    tier_used TEXT,
    
    -- Context
    user_agent TEXT,
    ip_address INET,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for usage
CREATE INDEX idx_template_usage_template_id ON template_usage(template_id);
CREATE INDEX idx_template_usage_user_id ON template_usage(user_id);
CREATE INDEX idx_template_usage_created_at ON template_usage(created_at DESC);
CREATE INDEX idx_template_usage_tier_used ON template_usage(tier_used);


-- 4. TEMPLATE FEEDBACK TABLE
-- Collect user feedback
CREATE TABLE IF NOT EXISTS template_feedback (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL REFERENCES templates(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Feedback
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    accuracy_rating INTEGER CHECK (accuracy_rating >= 1 AND accuracy_rating <= 5),
    comments TEXT,
    
    -- Issues
    incorrect_mappings JSONB,
    missing_fields TEXT[],
    
    -- Status
    status TEXT DEFAULT 'pending',
    resolution_notes TEXT,
    resolved_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    resolved_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Constraints
    CONSTRAINT valid_status CHECK (status IN ('pending', 'reviewed', 'resolved'))
);

-- Indexes for feedback
CREATE INDEX idx_template_feedback_template_id ON template_feedback(template_id);
CREATE INDEX idx_template_feedback_user_id ON template_feedback(user_id);
CREATE INDEX idx_template_feedback_status ON template_feedback(status);
CREATE INDEX idx_template_feedback_rating ON template_feedback(rating);


-- 5. FORM SUBMISSIONS TABLE
-- Track all form submissions
CREATE TABLE IF NOT EXISTS form_submissions (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    
    -- Form details
    template_id UUID REFERENCES templates(id) ON DELETE SET NULL,
    form_type TEXT,
    
    -- Processing
    tier_used TEXT NOT NULL,
    tier_selected TEXT,
    coverage_achieved DECIMAL(5,2),
    fields_filled INTEGER,
    total_fields INTEGER,
    
    -- Cost
    cost DECIMAL(10,4) DEFAULT 0.00,
    
    -- Files (stored in Supabase Storage)
    original_file_path TEXT,
    filled_file_path TEXT,
    
    -- Status
    status TEXT DEFAULT 'completed',
    error_message TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    
    -- Constraints
    CONSTRAINT valid_tier CHECK (tier_used IN ('auto', 'template', 'free', 'premium')),
    CONSTRAINT valid_status CHECK (status IN ('processing', 'completed', 'failed'))
);

-- Indexes for submissions
CREATE INDEX idx_form_submissions_user_id ON form_submissions(user_id);
CREATE INDEX idx_form_submissions_template_id ON form_submissions(template_id);
CREATE INDEX idx_form_submissions_tier_used ON form_submissions(tier_used);
CREATE INDEX idx_form_submissions_created_at ON form_submissions(created_at DESC);
CREATE INDEX idx_form_submissions_status ON form_submissions(status);


-- ============================================
-- ROW LEVEL SECURITY (RLS)
-- ============================================

-- Enable RLS
ALTER TABLE templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE template_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE template_usage ENABLE ROW LEVEL SECURITY;
ALTER TABLE template_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE form_submissions ENABLE ROW LEVEL SECURITY;

-- Templates: Everyone can read active approved templates
CREATE POLICY "Anyone can read active templates"
    ON templates FOR SELECT
    USING (is_active = true AND status = 'approved');

-- Templates: Authenticated users can manage templates (for now)
-- TODO: Update this later to check for admin role once you have admin system
CREATE POLICY "Authenticated users can manage templates"
    ON templates FOR ALL
    USING (auth.uid() IS NOT NULL);

-- Template Usage: Users can see their own
CREATE POLICY "Users can see their own usage"
    ON template_usage FOR SELECT
    USING (auth.uid() = user_id);

-- Template Usage: System can insert
CREATE POLICY "System can track usage"
    ON template_usage FOR INSERT
    WITH CHECK (true);

-- Template Feedback: Users can create
CREATE POLICY "Users can create feedback"
    ON template_feedback FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- Template Feedback: Users can see their own
CREATE POLICY "Users can see their own feedback"
    ON template_feedback FOR SELECT
    USING (auth.uid() = user_id);

-- Form Submissions: Users can see their own
CREATE POLICY "Users can see their own submissions"
    ON form_submissions FOR SELECT
    USING (auth.uid() = user_id);

-- Form Submissions: Users can create
CREATE POLICY "Users can create submissions"
    ON form_submissions FOR INSERT
    WITH CHECK (auth.uid() = user_id);


-- ============================================
-- HELPER FUNCTIONS
-- ============================================

-- Get template by form_id
CREATE OR REPLACE FUNCTION get_template_by_form_id(p_form_id TEXT)
RETURNS JSONB AS $$
    SELECT row_to_json(t)::jsonb
    FROM templates t
    WHERE t.form_id = p_form_id
        AND t.is_active = true
        AND t.status = 'approved'
    LIMIT 1;
$$ LANGUAGE sql STABLE;

-- Get template stats
CREATE OR REPLACE FUNCTION get_template_stats(p_template_id UUID)
RETURNS JSONB AS $$
    SELECT jsonb_build_object(
        'total_uses', COUNT(*),
        'unique_users', COUNT(DISTINCT user_id),
        'avg_coverage', AVG(coverage_achieved),
        'success_rate', AVG(CASE WHEN success THEN 1 ELSE 0 END) * 100,
        'uses_last_7_days', COUNT(*) FILTER (WHERE created_at > NOW() - INTERVAL '7 days'),
        'uses_last_30_days', COUNT(*) FILTER (WHERE created_at > NOW() - INTERVAL '30 days')
    )
    FROM template_usage
    WHERE template_id = p_template_id;
$$ LANGUAGE sql STABLE;

-- Record template usage
CREATE OR REPLACE FUNCTION record_template_usage(
    p_template_id UUID,
    p_user_id UUID,
    p_filled_fields INTEGER,
    p_coverage_achieved DECIMAL,
    p_tier_used TEXT,
    p_processing_time_ms INTEGER DEFAULT NULL
) RETURNS UUID AS $$
DECLARE
    v_usage_id UUID;
BEGIN
    INSERT INTO template_usage (
        template_id,
        user_id,
        filled_fields,
        coverage_achieved,
        tier_used,
        processing_time_ms,
        success
    ) VALUES (
        p_template_id,
        p_user_id,
        p_filled_fields,
        p_coverage_achieved,
        p_tier_used,
        p_processing_time_ms,
        true
    )
    RETURNING id INTO v_usage_id;
    
    RETURN v_usage_id;
END;
$$ LANGUAGE plpgsql;

-- Get popular templates
CREATE OR REPLACE FUNCTION get_popular_templates(p_limit INTEGER DEFAULT 10)
RETURNS TABLE (
    template_id UUID,
    form_id TEXT,
    form_name TEXT,
    total_uses BIGINT,
    avg_coverage NUMERIC
) AS $$
    SELECT 
        t.id AS template_id,
        t.form_id,
        t.form_name,
        COUNT(tu.id) AS total_uses,
        AVG(tu.coverage_achieved) AS avg_coverage
    FROM templates t
    LEFT JOIN template_usage tu ON t.id = tu.template_id
    WHERE t.is_active = true AND t.status = 'approved'
    GROUP BY t.id, t.form_id, t.form_name
    ORDER BY COUNT(tu.id) DESC
    LIMIT p_limit;
$$ LANGUAGE sql STABLE;

-- Import template from JSON
CREATE OR REPLACE FUNCTION import_template_from_json(
    p_form_id TEXT,
    p_form_name TEXT,
    p_form_version TEXT,
    p_field_mappings JSONB,
    p_total_fields INTEGER
) RETURNS UUID AS $$
DECLARE
    v_template_id UUID;
    v_mapped_fields INTEGER;
BEGIN
    -- Count mapped fields (number of keys in JSON object)
    SELECT COUNT(*) INTO v_mapped_fields
    FROM jsonb_object_keys(p_field_mappings);
    
    -- Insert template
    INSERT INTO templates (
        form_id,
        form_name,
        form_version,
        field_mappings,
        total_fields,
        mapped_fields,
        status,
        is_active
    ) VALUES (
        p_form_id,
        p_form_name,
        p_form_version,
        p_field_mappings,
        p_total_fields,
        v_mapped_fields,
        'approved',
        true
    )
    RETURNING id INTO v_template_id;
    
    -- Create initial version
    INSERT INTO template_versions (
        template_id,
        version_number,
        field_mappings,
        total_fields,
        mapped_fields,
        change_notes
    ) VALUES (
        v_template_id,
        1,
        p_field_mappings,
        p_total_fields,
        v_mapped_fields,
        'Initial import from JSON file'
    );
    
    RETURN v_template_id;
END;
$$ LANGUAGE plpgsql;


-- ============================================
-- COMMENTS
-- ============================================

COMMENT ON TABLE templates IS 'Store form template definitions';
COMMENT ON TABLE template_versions IS 'Track template version history';
COMMENT ON TABLE template_usage IS 'Analytics for template usage';
COMMENT ON TABLE template_feedback IS 'User feedback on templates';
COMMENT ON TABLE form_submissions IS 'Track all form submissions';

COMMENT ON FUNCTION get_template_by_form_id IS 'Get active template by form_id';
COMMENT ON FUNCTION get_template_stats IS 'Get usage statistics for a template';
COMMENT ON FUNCTION record_template_usage IS 'Record a template usage event';
COMMENT ON FUNCTION get_popular_templates IS 'Get most popular templates';
COMMENT ON FUNCTION import_template_from_json IS 'Import template from JSON file';

