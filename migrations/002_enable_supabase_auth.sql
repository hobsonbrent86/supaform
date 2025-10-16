-- Migration: Enable Supabase Auth and update RLS policies
-- Created: 2025-10-14
-- Description: This migration enables Supabase Auth integration by creating
--              a trigger that automatically creates user records when users sign up

-- Create a function to handle new user signups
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
  );
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create a trigger to automatically create user record on signup
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Drop existing policies
DROP POLICY IF EXISTS "Users can view their own data" ON users;
DROP POLICY IF EXISTS "Users can update their own data" ON users;
DROP POLICY IF EXISTS "Users can view their own forms" ON forms;
DROP POLICY IF EXISTS "Users can insert their own forms" ON forms;
DROP POLICY IF EXISTS "Users can update their own forms" ON forms;
DROP POLICY IF EXISTS "Users can delete their own forms" ON forms;
DROP POLICY IF EXISTS "Users can view their own info" ON user_info;
DROP POLICY IF EXISTS "Users can insert their own info" ON user_info;
DROP POLICY IF EXISTS "Users can update their own info" ON user_info;
DROP POLICY IF EXISTS "Users can delete their own info" ON user_info;

-- Create updated RLS policies for users table
CREATE POLICY "Users can view their own data" ON users
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update their own data" ON users
    FOR UPDATE USING (auth.uid() = id);

CREATE POLICY "Service role can manage users" ON users
    FOR ALL USING (auth.jwt() ->> 'role' = 'service_role');

-- Create updated RLS policies for forms table
CREATE POLICY "Users can view their own forms" ON forms
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own forms" ON forms
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own forms" ON forms
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own forms" ON forms
    FOR DELETE USING (auth.uid() = user_id);

CREATE POLICY "Service role can manage forms" ON forms
    FOR ALL USING (auth.jwt() ->> 'role' = 'service_role');

-- Create updated RLS policies for user_info table
CREATE POLICY "Users can view their own info" ON user_info
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own info" ON user_info
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own info" ON user_info
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own info" ON user_info
    FOR DELETE USING (auth.uid() = user_id);

CREATE POLICY "Service role can manage user_info" ON user_info
    FOR ALL USING (auth.jwt() ->> 'role' = 'service_role');

-- Grant necessary permissions
GRANT USAGE ON SCHEMA auth TO postgres, anon, authenticated, service_role;
GRANT SELECT ON auth.users TO postgres, authenticated, service_role;

-- Comments for documentation
COMMENT ON FUNCTION public.handle_new_user() IS 'Automatically creates a user record in public.users when a new auth user signs up';
COMMENT ON TRIGGER on_auth_user_created ON auth.users IS 'Triggers handle_new_user() function on new user signup';


