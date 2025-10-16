-- Migration: Add admin roles and RBAC
-- Purpose: Enable admin-only access to template management

-- Add role column to users table
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS role TEXT DEFAULT 'user' CHECK (role IN ('user', 'admin', 'superadmin'));

-- Add created_at if not exists
ALTER TABLE users 
ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT NOW();

-- Create index on role for fast lookups
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

-- Add comment
COMMENT ON COLUMN users.role IS 'User role: user (default), admin (template management), superadmin (full system access)';

-- Set your user as superadmin (update with your actual user_id after you know it)
-- You'll need to run this manually after you know your user ID:
-- UPDATE users SET role = 'superadmin' WHERE email = 'your-email@example.com';

-- Create admin activity log table
CREATE TABLE IF NOT EXISTS admin_activity (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    action TEXT NOT NULL,
    resource_type TEXT,
    resource_id TEXT,
    details JSONB,
    ip_address TEXT,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Enable RLS on admin activity
ALTER TABLE admin_activity ENABLE ROW LEVEL SECURITY;

-- Admin activity policies
CREATE POLICY "Admins can view all activity"
    ON admin_activity FOR SELECT
    TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM users 
            WHERE users.id = auth.uid() 
            AND users.role IN ('admin', 'superadmin')
        )
    );

CREATE POLICY "System can insert activity"
    ON admin_activity FOR INSERT
    TO authenticated
    WITH CHECK (true);

-- Create index for activity lookups
CREATE INDEX IF NOT EXISTS idx_admin_activity_user_id ON admin_activity(user_id);
CREATE INDEX IF NOT EXISTS idx_admin_activity_created_at ON admin_activity(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_admin_activity_resource ON admin_activity(resource_type, resource_id);

-- Create helper function to check if user is admin
CREATE OR REPLACE FUNCTION is_admin(user_id UUID)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN EXISTS (
        SELECT 1 FROM users 
        WHERE id = user_id 
        AND role IN ('admin', 'superadmin')
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create helper function to log admin activity
CREATE OR REPLACE FUNCTION log_admin_activity(
    p_user_id UUID,
    p_action TEXT,
    p_resource_type TEXT DEFAULT NULL,
    p_resource_id TEXT DEFAULT NULL,
    p_details JSONB DEFAULT NULL
)
RETURNS UUID AS $$
DECLARE
    activity_id UUID;
BEGIN
    INSERT INTO admin_activity (
        user_id,
        action,
        resource_type,
        resource_id,
        details
    ) VALUES (
        p_user_id,
        p_action,
        p_resource_type,
        p_resource_id,
        p_details
    )
    RETURNING id INTO activity_id;
    
    RETURN activity_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Grant execute permissions
GRANT EXECUTE ON FUNCTION is_admin(UUID) TO authenticated;
GRANT EXECUTE ON FUNCTION log_admin_activity(UUID, TEXT, TEXT, TEXT, JSONB) TO authenticated;

