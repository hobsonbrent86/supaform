# 🗄️ Template Database Schema

## Why Store Templates in Supabase?

### Current (JSON Files) ❌
```
Problem with JSON files:
- Hard to update across servers
- No version history
- No analytics
- No collaboration
- Can't query
- No access control
```

### Future (Supabase) ✅
```
Benefits:
- Centralized storage
- Version history
- Real-time updates
- Easy queries
- Access control
- Analytics built-in
- Collaboration ready
```

---

## Complete Database Schema

### Core Tables

#### 1. `templates`
**Purpose:** Store template definitions and metadata

```sql
CREATE TABLE templates (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    form_id TEXT NOT NULL UNIQUE, -- 'i-130', 'i-485', etc.
    form_name TEXT NOT NULL, -- 'I-130 Petition for Alien Relative'
    form_version TEXT, -- '12/11/17', 'Rev. 08/20/21'
    
    -- Template data
    field_mappings JSONB NOT NULL, -- { "pdf_field": "profile_field" }
    total_fields INTEGER NOT NULL,
    mapped_fields INTEGER NOT NULL,
    coverage DECIMAL(5,2) GENERATED ALWAYS AS (
        (mapped_fields::DECIMAL / NULLIF(total_fields, 0) * 100)
    ) STORED,
    
    -- Metadata
    category TEXT, -- 'immigration', 'tax', 'legal', etc.
    tags TEXT[], -- ['uscis', 'petition', 'family']
    description TEXT,
    
    -- Status
    status TEXT NOT NULL DEFAULT 'draft', -- 'draft', 'review', 'approved', 'deprecated'
    is_active BOOLEAN DEFAULT false,
    
    -- Source tracking
    source_url TEXT, -- Where form was downloaded
    pdf_hash TEXT, -- Hash of source PDF for verification
    
    -- Admin
    created_by UUID REFERENCES auth.users(id),
    reviewed_by UUID REFERENCES auth.users(id),
    approved_by UUID REFERENCES auth.users(id),
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    approved_at TIMESTAMPTZ,
    
    -- Constraints
    CONSTRAINT valid_status CHECK (status IN ('draft', 'review', 'approved', 'deprecated')),
    CONSTRAINT valid_coverage CHECK (coverage >= 0 AND coverage <= 100)
);

-- Indexes
CREATE INDEX idx_templates_form_id ON templates(form_id);
CREATE INDEX idx_templates_status ON templates(status);
CREATE INDEX idx_templates_category ON templates(category);
CREATE INDEX idx_templates_is_active ON templates(is_active);
CREATE INDEX idx_templates_coverage ON templates(coverage);

-- Full text search
CREATE INDEX idx_templates_search ON templates USING GIN (
    to_tsvector('english', form_name || ' ' || COALESCE(description, ''))
);
```

---

#### 2. `template_versions`
**Purpose:** Track template history and changes

```sql
CREATE TABLE template_versions (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL REFERENCES templates(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL,
    
    -- Snapshot of template at this version
    field_mappings JSONB NOT NULL,
    total_fields INTEGER NOT NULL,
    mapped_fields INTEGER NOT NULL,
    
    -- Change tracking
    changed_by UUID REFERENCES auth.users(id),
    change_notes TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Constraints
    UNIQUE(template_id, version_number)
);

-- Indexes
CREATE INDEX idx_template_versions_template_id ON template_versions(template_id);
CREATE INDEX idx_template_versions_created_at ON template_versions(created_at DESC);
```

---

#### 3. `template_usage`
**Purpose:** Track how templates are used (analytics)

```sql
CREATE TABLE template_usage (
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
    tier_used TEXT, -- 'template', 'free', 'premium'
    
    -- Context
    user_agent TEXT,
    ip_address INET,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_template_usage_template_id ON template_usage(template_id);
CREATE INDEX idx_template_usage_user_id ON template_usage(user_id);
CREATE INDEX idx_template_usage_created_at ON template_usage(created_at DESC);
CREATE INDEX idx_template_usage_tier_used ON template_usage(tier_used);

-- Partitioning (for scale)
-- Partition by month for time-series data
```

---

#### 4. `template_feedback`
**Purpose:** Collect user feedback on template quality

```sql
CREATE TABLE template_feedback (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL REFERENCES templates(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Feedback
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    accuracy_rating INTEGER CHECK (accuracy_rating >= 1 AND accuracy_rating <= 5),
    comments TEXT,
    
    -- Issues reported
    incorrect_mappings JSONB, -- { "pdf_field": "expected_profile_field" }
    missing_fields TEXT[],
    
    -- Status
    status TEXT DEFAULT 'pending', -- 'pending', 'reviewed', 'resolved'
    resolution_notes TEXT,
    resolved_by UUID REFERENCES auth.users(id),
    resolved_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Constraints
    CONSTRAINT valid_status CHECK (status IN ('pending', 'reviewed', 'resolved'))
);

-- Indexes
CREATE INDEX idx_template_feedback_template_id ON template_feedback(template_id);
CREATE INDEX idx_template_feedback_user_id ON template_feedback(user_id);
CREATE INDEX idx_template_feedback_status ON template_feedback(status);
CREATE INDEX idx_template_feedback_rating ON template_feedback(rating);
```

---

#### 5. `form_submissions`
**Purpose:** Track all form submissions (for analytics and user history)

```sql
CREATE TABLE form_submissions (
    -- Identity
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    
    -- Form details
    template_id UUID REFERENCES templates(id) ON DELETE SET NULL,
    form_type TEXT, -- May not have template
    
    -- Processing
    tier_used TEXT NOT NULL, -- 'auto', 'template', 'free', 'premium'
    tier_selected TEXT, -- What user selected
    coverage_achieved DECIMAL(5,2),
    fields_filled INTEGER,
    total_fields INTEGER,
    
    -- Cost tracking
    cost DECIMAL(10,4) DEFAULT 0.00,
    
    -- Files (stored in Supabase Storage)
    original_file_path TEXT, -- storage path
    filled_file_path TEXT, -- storage path
    
    -- Status
    status TEXT DEFAULT 'completed', -- 'processing', 'completed', 'failed'
    error_message TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    
    -- Constraints
    CONSTRAINT valid_tier CHECK (tier_used IN ('auto', 'template', 'free', 'premium')),
    CONSTRAINT valid_status CHECK (status IN ('processing', 'completed', 'failed'))
);

-- Indexes
CREATE INDEX idx_form_submissions_user_id ON form_submissions(user_id);
CREATE INDEX idx_form_submissions_template_id ON form_submissions(template_id);
CREATE INDEX idx_form_submissions_tier_used ON form_submissions(tier_used);
CREATE INDEX idx_form_submissions_created_at ON form_submissions(created_at DESC);
CREATE INDEX idx_form_submissions_status ON form_submissions(status);
```

---

#### 6. `template_analytics` (Materialized View)
**Purpose:** Pre-computed analytics for dashboard

```sql
CREATE MATERIALIZED VIEW template_analytics AS
SELECT 
    t.id AS template_id,
    t.form_id,
    t.form_name,
    t.category,
    t.coverage AS base_coverage,
    
    -- Usage stats
    COUNT(tu.id) AS total_uses,
    COUNT(DISTINCT tu.user_id) AS unique_users,
    AVG(tu.coverage_achieved) AS avg_coverage_achieved,
    AVG(tu.processing_time_ms) AS avg_processing_time,
    
    -- User satisfaction
    AVG(tf.rating) AS avg_rating,
    COUNT(tf.id) FILTER (WHERE tf.rating >= 4) AS positive_feedback_count,
    COUNT(tf.id) FILTER (WHERE tf.rating <= 2) AS negative_feedback_count,
    
    -- Recent activity
    MAX(tu.created_at) AS last_used_at,
    COUNT(tu.id) FILTER (WHERE tu.created_at > NOW() - INTERVAL '30 days') AS uses_last_30_days,
    
    -- Issues
    COUNT(tf.id) FILTER (WHERE tf.status = 'pending') AS pending_issues
    
FROM templates t
LEFT JOIN template_usage tu ON t.id = tu.template_id
LEFT JOIN template_feedback tf ON t.id = tf.template_id
WHERE t.is_active = true
GROUP BY t.id, t.form_id, t.form_name, t.category, t.coverage;

-- Refresh periodically
CREATE INDEX idx_template_analytics_form_id ON template_analytics(form_id);
CREATE INDEX idx_template_analytics_total_uses ON template_analytics(total_uses DESC);
CREATE INDEX idx_template_analytics_avg_rating ON template_analytics(avg_rating DESC);

-- Auto-refresh (run daily)
-- SELECT refresh_materialized_view_concurrently('template_analytics');
```

---

### Helper Tables

#### 7. `template_field_mappings` (Normalized - Optional)
**Purpose:** Store field mappings separately for advanced queries

```sql
CREATE TABLE template_field_mappings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL REFERENCES templates(id) ON DELETE CASCADE,
    
    -- Field details
    pdf_field_name TEXT NOT NULL,
    profile_field_name TEXT NOT NULL,
    field_type TEXT, -- 'text', 'date', 'checkbox', etc.
    
    -- Metadata
    confidence DECIMAL(3,2), -- If auto-mapped
    manually_verified BOOLEAN DEFAULT false,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(template_id, pdf_field_name)
);

-- Indexes
CREATE INDEX idx_template_field_mappings_template_id ON template_field_mappings(template_id);
CREATE INDEX idx_template_field_mappings_profile_field ON template_field_mappings(profile_field_name);
```

---

## Migration from JSON Files

```sql
-- Migration script to import existing JSON templates

CREATE OR REPLACE FUNCTION import_template_from_json(
    p_form_id TEXT,
    p_json_data JSONB
) RETURNS UUID AS $$
DECLARE
    v_template_id UUID;
BEGIN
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
        p_json_data->>'form_name',
        p_json_data->>'version',
        p_json_data->'field_mappings',
        (p_json_data->>'total_fields')::INTEGER,
        jsonb_object_keys(p_json_data->'field_mappings')::INTEGER,
        'approved', -- Assume existing templates are approved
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
        p_json_data->'field_mappings',
        (p_json_data->>'total_fields')::INTEGER,
        jsonb_object_keys(p_json_data->'field_mappings')::INTEGER,
        'Initial import from JSON file'
    );
    
    RETURN v_template_id;
END;
$$ LANGUAGE plpgsql;

-- Usage:
-- SELECT import_template_from_json('i-130', '{"form_name": "...", ...}'::jsonb);
```

---

## Row Level Security (RLS)

```sql
-- Enable RLS
ALTER TABLE templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE template_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE template_usage ENABLE ROW LEVEL SECURITY;
ALTER TABLE template_feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE form_submissions ENABLE ROW LEVEL SECURITY;

-- Templates: Everyone can read active templates
CREATE POLICY "Anyone can read active templates"
    ON templates FOR SELECT
    USING (is_active = true AND status = 'approved');

-- Templates: Admins can do anything
CREATE POLICY "Admins can manage templates"
    ON templates FOR ALL
    USING (
        auth.uid() IN (
            SELECT user_id FROM profiles WHERE role = 'admin'
        )
    );

-- Template Usage: Users can see their own usage
CREATE POLICY "Users can see their own usage"
    ON template_usage FOR SELECT
    USING (auth.uid() = user_id);

-- Template Usage: System can insert (no user check)
CREATE POLICY "System can track usage"
    ON template_usage FOR INSERT
    WITH CHECK (true);

-- Template Feedback: Users can create feedback
CREATE POLICY "Users can create feedback"
    ON template_feedback FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- Template Feedback: Users can see their own feedback
CREATE POLICY "Users can see their own feedback"
    ON template_feedback FOR SELECT
    USING (auth.uid() = user_id);

-- Form Submissions: Users can see their own submissions
CREATE POLICY "Users can see their own submissions"
    ON form_submissions FOR SELECT
    USING (auth.uid() = user_id);

-- Form Submissions: Users can create submissions
CREATE POLICY "Users can create submissions"
    ON form_submissions FOR INSERT
    WITH CHECK (auth.uid() = user_id);
```

---

## API Functions

```sql
-- Get active template by form_id
CREATE OR REPLACE FUNCTION get_template_by_form_id(p_form_id TEXT)
RETURNS JSONB AS $$
    SELECT row_to_json(t)::jsonb
    FROM templates t
    WHERE t.form_id = p_form_id
        AND t.is_active = true
        AND t.status = 'approved'
    LIMIT 1;
$$ LANGUAGE sql STABLE;

-- Get template usage stats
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
    avg_rating NUMERIC
) AS $$
    SELECT 
        ta.template_id,
        ta.form_id,
        ta.form_name,
        ta.total_uses,
        ta.avg_rating
    FROM template_analytics ta
    ORDER BY ta.total_uses DESC
    LIMIT p_limit;
$$ LANGUAGE sql STABLE;
```

---

## Python Integration

```python
# template_db.py - Supabase integration

from supabase import create_client
from typing import Dict, Optional, List
import json

class TemplateDB:
    def __init__(self, supabase_client):
        self.supabase = supabase_client
    
    def get_template(self, form_id: str) -> Optional[Dict]:
        """Get active template by form_id."""
        response = self.supabase.table('templates') \
            .select('*') \
            .eq('form_id', form_id) \
            .eq('is_active', True) \
            .eq('status', 'approved') \
            .single() \
            .execute()
        
        return response.data if response.data else None
    
    def create_template(self, template_data: Dict) -> str:
        """Create new template."""
        response = self.supabase.table('templates') \
            .insert(template_data) \
            .execute()
        
        return response.data[0]['id']
    
    def update_template(self, template_id: str, updates: Dict):
        """Update existing template."""
        # Create new version first
        template = self.get_template_by_id(template_id)
        
        self.supabase.table('template_versions').insert({
            'template_id': template_id,
            'version_number': template['version_count'] + 1,
            'field_mappings': template['field_mappings'],
            'total_fields': template['total_fields'],
            'mapped_fields': template['mapped_fields'],
            'changed_by': updates.get('changed_by'),
            'change_notes': updates.get('change_notes')
        }).execute()
        
        # Update template
        self.supabase.table('templates') \
            .update(updates) \
            .eq('id', template_id) \
            .execute()
    
    def record_usage(
        self,
        template_id: str,
        user_id: str,
        filled_fields: int,
        coverage: float,
        tier_used: str,
        processing_time_ms: int = None
    ):
        """Record template usage."""
        self.supabase.rpc('record_template_usage', {
            'p_template_id': template_id,
            'p_user_id': user_id,
            'p_filled_fields': filled_fields,
            'p_coverage_achieved': coverage,
            'p_tier_used': tier_used,
            'p_processing_time_ms': processing_time_ms
        }).execute()
    
    def submit_feedback(
        self,
        template_id: str,
        user_id: str,
        rating: int,
        comments: str = None,
        incorrect_mappings: Dict = None
    ):
        """Submit user feedback."""
        self.supabase.table('template_feedback').insert({
            'template_id': template_id,
            'user_id': user_id,
            'rating': rating,
            'comments': comments,
            'incorrect_mappings': incorrect_mappings
        }).execute()
    
    def get_template_stats(self, template_id: str) -> Dict:
        """Get template usage statistics."""
        response = self.supabase.rpc('get_template_stats', {
            'p_template_id': template_id
        }).execute()
        
        return response.data
    
    def list_templates(
        self,
        category: str = None,
        limit: int = 100
    ) -> List[Dict]:
        """List all active templates."""
        query = self.supabase.table('templates') \
            .select('*') \
            .eq('is_active', True) \
            .eq('status', 'approved') \
            .order('form_name')
        
        if category:
            query = query.eq('category', category)
        
        response = query.limit(limit).execute()
        return response.data
    
    def get_popular_templates(self, limit: int = 10) -> List[Dict]:
        """Get most popular templates."""
        response = self.supabase.rpc('get_popular_templates', {
            'p_limit': limit
        }).execute()
        
        return response.data
```

---

## What Else to Store?

### Additional Valuable Data:

1. **User Form Drafts**
```sql
CREATE TABLE form_drafts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id),
    template_id UUID REFERENCES templates(id),
    
    -- Draft data
    field_values JSONB, -- { "profile_field": "value" }
    progress INTEGER, -- % complete
    
    -- Metadata
    form_name TEXT,
    last_edited_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

2. **API Usage Tracking** (for billing)
```sql
CREATE TABLE api_usage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id),
    
    -- Usage
    tier_used TEXT NOT NULL,
    cost DECIMAL(10,4) DEFAULT 0.00,
    api_calls INTEGER DEFAULT 1,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

3. **Form Catalog** (scraped forms)
```sql
CREATE TABLE form_catalog (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Form details
    form_id TEXT UNIQUE,
    form_name TEXT NOT NULL,
    agency TEXT, -- 'USCIS', 'IRS', etc.
    category TEXT,
    
    -- Source
    source_url TEXT,
    current_version TEXT,
    pdf_url TEXT,
    
    -- Status
    has_template BOOLEAN DEFAULT false,
    template_id UUID REFERENCES templates(id),
    
    -- Timestamps
    discovered_at TIMESTAMPTZ DEFAULT NOW(),
    last_checked_at TIMESTAMPTZ
);
```

---

## Summary

### Core Tables (Must Have):
1. ✅ `templates` - Template definitions
2. ✅ `template_versions` - Version history
3. ✅ `template_usage` - Analytics
4. ✅ `template_feedback` - User feedback
5. ✅ `form_submissions` - Submission tracking

### Nice to Have:
6. ⭐ `template_analytics` - Pre-computed stats
7. ⭐ `form_drafts` - Save user progress
8. ⭐ `api_usage` - Billing data
9. ⭐ `form_catalog` - Scraped forms directory

### Benefits:
- ✅ Centralized storage
- ✅ Real-time updates
- ✅ Analytics built-in
- ✅ Version control
- ✅ User feedback loop
- ✅ Access control
- ✅ Scalable

---

**Next Step:** Create migration script to move from JSON → Supabase! 🚀

