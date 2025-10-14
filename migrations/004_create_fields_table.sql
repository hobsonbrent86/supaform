-- Migration: Create fields table for field normalization and mapping
-- Created: 2025-10-14
-- Purpose: Normalize form field variations to a canonical field name schema

-- Create fields table
CREATE TABLE IF NOT EXISTS fields (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    
    -- Canonical field name (e.g., "applicant.first_name", "spouse.date_of_birth")
    canonical_name TEXT UNIQUE NOT NULL,
    
    -- Human-readable display name
    display_name TEXT NOT NULL,
    
    -- Category/context for organizing fields (e.g., "applicant", "spouse", "child", "employment")
    category TEXT NOT NULL,
    
    -- Field type for validation (e.g., "text", "date", "phone", "email", "address")
    field_type TEXT NOT NULL DEFAULT 'text',
    
    -- Array of aliases, variations, and nicknames for this field
    -- This allows mapping "First Name", "fname", "given name" -> "applicant.first_name"
    aliases TEXT[] DEFAULT '{}',
    
    -- Description or notes about this field
    description TEXT,
    
    -- Confidence score if this field was auto-discovered (0-1)
    confidence FLOAT,
    
    -- Whether this field is active and should be used for mapping
    is_active BOOLEAN DEFAULT TRUE,
    
    -- How many times this field has been detected/used
    usage_count INTEGER DEFAULT 0,
    
    -- Metadata for additional field properties (JSON)
    metadata JSONB DEFAULT '{}',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_fields_canonical_name ON fields(canonical_name);
CREATE INDEX IF NOT EXISTS idx_fields_category ON fields(category);
CREATE INDEX IF NOT EXISTS idx_fields_field_type ON fields(field_type);
CREATE INDEX IF NOT EXISTS idx_fields_is_active ON fields(is_active);
CREATE INDEX IF NOT EXISTS idx_fields_aliases ON fields USING GIN(aliases);

-- Create trigger for updated_at
CREATE TRIGGER update_fields_updated_at BEFORE UPDATE ON fields
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Create a mapping table to track field discoveries from forms
CREATE TABLE IF NOT EXISTS field_discoveries (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    
    -- The raw field label detected from a form
    detected_label TEXT NOT NULL,
    
    -- The canonical field it was mapped to (foreign key)
    mapped_field_id UUID REFERENCES fields(id) ON DELETE SET NULL,
    
    -- The form this was detected in
    form_id UUID REFERENCES forms(id) ON DELETE CASCADE,
    
    -- User who submitted the form
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    
    -- Confidence of the mapping (0-1)
    mapping_confidence FLOAT,
    
    -- Method used for mapping (e.g., "direct", "fuzzy", "openai", "manual")
    mapping_method TEXT,
    
    -- Whether this mapping was verified/approved by a user
    is_verified BOOLEAN DEFAULT FALSE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for field_discoveries
CREATE INDEX IF NOT EXISTS idx_field_discoveries_detected_label ON field_discoveries(detected_label);
CREATE INDEX IF NOT EXISTS idx_field_discoveries_mapped_field_id ON field_discoveries(mapped_field_id);
CREATE INDEX IF NOT EXISTS idx_field_discoveries_form_id ON field_discoveries(form_id);
CREATE INDEX IF NOT EXISTS idx_field_discoveries_user_id ON field_discoveries(user_id);

-- Enable Row Level Security
ALTER TABLE fields ENABLE ROW LEVEL SECURITY;
ALTER TABLE field_discoveries ENABLE ROW LEVEL SECURITY;

-- Fields table policies (read-only for users, admin managed)
CREATE POLICY "Anyone can view active fields" ON fields
    FOR SELECT USING (is_active = TRUE);

CREATE POLICY "Service role can manage fields" ON fields
    FOR ALL USING (auth.role() = 'service_role');

-- Field discoveries policies (users can view their own discoveries)
CREATE POLICY "Users can view their own discoveries" ON field_discoveries
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own discoveries" ON field_discoveries
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Service role can manage all discoveries" ON field_discoveries
    FOR ALL USING (auth.role() = 'service_role');

-- Insert common field mappings to start with
-- Applicant fields
INSERT INTO fields (canonical_name, display_name, category, field_type, aliases, description) VALUES
('applicant.first_name', 'First Name', 'applicant', 'text', 
 ARRAY['first name', 'first', 'fname', 'given name', 'name'], 
 'Applicant first/given name'),
 
('applicant.middle_name', 'Middle Name', 'applicant', 'text',
 ARRAY['middle name', 'middle', 'middle initial', 'other names', 'other name'],
 'Applicant middle name or initial'),
 
('applicant.last_name', 'Last Name', 'applicant', 'text',
 ARRAY['last name', 'last', 'lname', 'surname', 'family name', 'maiden name', 'prior'],
 'Applicant last/family name'),
 
('applicant.full_name', 'Full Name', 'applicant', 'text',
 ARRAY['full name', 'name', 'legal name'],
 'Applicant full legal name'),

('applicant.date_of_birth', 'Date of Birth', 'applicant', 'date',
 ARRAY['date of birth', 'dob', 'birth date', 'birthdate', 'born', 'date'],
 'Applicant date of birth'),

('applicant.ssn', 'Social Security Number', 'applicant', 'text',
 ARRAY['ssn', 'social security', 'social security number'],
 'Applicant SSN'),

('applicant.alien_number', 'Alien Registration Number', 'applicant', 'text',
 ARRAY['alien number', 'a-number', 'a number', 'uscis number', 'registration number', 'alien registration', 'account number'],
 'USCIS Alien Registration Number'),

('applicant.gender', 'Gender', 'applicant', 'text',
 ARRAY['gender', 'sex'],
 'Applicant gender'),

('applicant.marital_status', 'Marital Status', 'applicant', 'text',
 ARRAY['marital status'],
 'Applicant marital status'),

('applicant.nationality', 'Nationality', 'applicant', 'text',
 ARRAY['nationality', 'country of birth', 'country of citizenship', 'citizenship'],
 'Applicant nationality/citizenship'),

-- Contact information
('applicant.email', 'Email Address', 'applicant', 'email',
 ARRAY['email', 'email address', 'e-mail'],
 'Applicant email address'),

('applicant.phone_mobile', 'Mobile Phone', 'applicant', 'phone',
 ARRAY['phone', 'phone number', 'telephone', 'mobile', 'mobile phone', 'cell', 'cell phone', 'contact number', 'number'],
 'Applicant mobile phone number'),

('applicant.phone_home', 'Home Phone', 'applicant', 'phone',
 ARRAY['home phone', 'home number'],
 'Applicant home phone number'),

('applicant.phone_work', 'Work Phone', 'applicant', 'phone',
 ARRAY['work phone', 'work number'],
 'Applicant work phone number'),

-- Address fields
('applicant.street_address_1', 'Street Address Line 1', 'applicant', 'address',
 ARRAY['address', 'street address', 'street', 'mailing address', 'address line 1', 'address 1'],
 'Applicant street address line 1'),

('applicant.street_address_2', 'Street Address Line 2', 'applicant', 'address',
 ARRAY['address line 2', 'address 2', 'apt', 'apartment', 'unit', 'suite', 'floor', 'box', 'c/o', 'care of'],
 'Applicant street address line 2 (apt, unit, etc)'),

('applicant.city', 'City', 'applicant', 'text',
 ARRAY['city', 'at', 'in', 'from', 'to', 'place of'],
 'Applicant city'),

('applicant.state', 'State/Province', 'applicant', 'text',
 ARRAY['state', 'state/province', 'province'],
 'Applicant state or province'),

('applicant.zip_code', 'ZIP/Postal Code', 'applicant', 'text',
 ARRAY['zip', 'zip code', 'postal code', 'zipcode', 'postal'],
 'Applicant ZIP or postal code'),

('applicant.country', 'Country', 'applicant', 'text',
 ARRAY['country', 'abroad'],
 'Applicant country'),

-- Spouse fields (same structure as applicant)
('spouse.first_name', 'Spouse First Name', 'spouse', 'text',
 ARRAY['spouse first name', 'spouse fname'],
 'Spouse first name'),

('spouse.middle_name', 'Spouse Middle Name', 'spouse', 'text',
 ARRAY['spouse middle name', 'spouse middle'],
 'Spouse middle name'),

('spouse.last_name', 'Spouse Last Name', 'spouse', 'text',
 ARRAY['spouse last name', 'spouse lname', 'spouse surname'],
 'Spouse last name'),

('spouse.date_of_birth', 'Spouse Date of Birth', 'spouse', 'date',
 ARRAY['spouse dob', 'spouse birth date', 'spouse birthdate'],
 'Spouse date of birth'),

('spouse.alien_number', 'Spouse Alien Number', 'spouse', 'text',
 ARRAY['spouse alien number', 'spouse a-number', 'spouse a number'],
 'Spouse alien registration number'),

-- Child fields
('child.first_name', 'Child First Name', 'child', 'text',
 ARRAY['child first name', 'child fname', 'children'],
 'Child first name'),

('child.middle_name', 'Child Middle Name', 'child', 'text',
 ARRAY['child middle name'],
 'Child middle name'),

('child.last_name', 'Child Last Name', 'child', 'text',
 ARRAY['child last name', 'child lname'],
 'Child last name'),

('child.date_of_birth', 'Child Date of Birth', 'child', 'date',
 ARRAY['child dob', 'child birth date', 'child born'],
 'Child date of birth'),

-- Employment fields
('employment.company_name', 'Company Name', 'employment', 'text',
 ARRAY['company', 'company name', 'employer', 'unemployed'],
 'Employer/company name'),

('employment.job_title', 'Job Title', 'employment', 'text',
 ARRAY['job title', 'title', 'position'],
 'Job title/position'),

('employment.department', 'Department', 'employment', 'text',
 ARRAY['department'],
 'Department'),

('employment.employee_id', 'Employee ID', 'employment', 'text',
 ARRAY['employee id', 'employee number'],
 'Employee identification number'),

-- Emergency contact
('emergency_contact.name', 'Emergency Contact Name', 'emergency_contact', 'text',
 ARRAY['emergency contact', 'emergency contact name'],
 'Emergency contact name'),

('emergency_contact.phone', 'Emergency Contact Phone', 'emergency_contact', 'phone',
 ARRAY['emergency phone', 'emergency contact phone'],
 'Emergency contact phone number'),

('emergency_contact.relationship', 'Emergency Contact Relationship', 'emergency_contact', 'text',
 ARRAY['relationship', 'emergency contact relationship'],
 'Relationship to emergency contact'),

-- Medical fields
('medical.blood_type', 'Blood Type', 'medical', 'text',
 ARRAY['blood type'],
 'Blood type'),

('medical.allergies', 'Allergies', 'medical', 'text',
 ARRAY['allergies'],
 'Known allergies'),

('medical.insurance_provider', 'Insurance Provider', 'medical', 'text',
 ARRAY['insurance', 'insurance provider'],
 'Medical insurance provider'),

('medical.insurance_policy_number', 'Insurance Policy Number', 'medical', 'text',
 ARRAY['policy number', 'insurance policy number'],
 'Insurance policy number'),

-- Education fields
('education.highest_degree', 'Highest Degree', 'education', 'text',
 ARRAY['degree', 'education'],
 'Highest education degree'),

('education.institution_name', 'Institution Name', 'education', 'text',
 ARRAY['school', 'university', 'college', 'institution'],
 'Educational institution name'),

('education.graduation_year', 'Graduation Year', 'education', 'text',
 ARRAY['year', 'yyyy', 'graduation year', 'class of', 'edition'],
 'Year of graduation'),

-- Legal/ID documents
('documents.drivers_license', 'Driver''s License', 'documents', 'text',
 ARRAY['driver''s license', 'drivers license', 'license number'],
 'Driver''s license number'),

('documents.passport_number', 'Passport Number', 'documents', 'text',
 ARRAY['passport', 'passport number'],
 'Passport number');

-- Log success
DO $$
BEGIN
    RAISE NOTICE 'Fields table created successfully with % initial field mappings', (SELECT COUNT(*) FROM fields);
END $$;

