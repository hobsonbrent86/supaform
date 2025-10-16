# Master Profile Guide

## Overview

The **Master Profile** feature allows users to store their personal information once and automatically fill it into any form they upload. The system intelligently matches detected form fields with your profile data.

## Features

### Comprehensive Field Coverage

The Master Profile includes over 50 standard fields organized into categories:

#### 📋 Personal Information
- First Name, Middle Name, Last Name
- Date of Birth
- Social Security Number
- Gender
- Marital Status
- Nationality/Citizenship

#### 📞 Contact Information
- Email Address
- Phone (Home, Mobile, Work)

#### 🏠 Address Information
- Street Address (Lines 1 & 2)
- City, State/Province
- ZIP/Postal Code
- Country

#### 💼 Employment Information
- Company Name
- Job Title
- Department
- Employee ID
- Employment Start Date
- Annual Salary

#### 🚨 Emergency Contact
- Emergency Contact Name
- Relationship
- Emergency Contact Phone

#### ⚕️ Medical Information
- Blood Type
- Allergies
- Medical Conditions
- Current Medications
- Insurance Provider
- Insurance Policy Number

#### 🎓 Education
- Highest Degree
- Institution Name
- Graduation Year
- Major/Field of Study

#### 🪪 Legal & Identity
- Driver's License Number
- Passport Number
- Veteran Status
- Disability Status

#### ℹ️ Additional Information
- Preferred Language
- Ethnicity/Race

## How It Works

### 1. Setting Up Your Profile

1. **Log in** to your Supaform account
2. Click the **"👤 Profile"** button in the top right
3. Fill in your information (you can fill as many or as few fields as you want)
4. Click **"💾 Save Profile"**

### 2. Automatic Form Filling

When you upload a form:

1. The AI detects all fillable fields in the form
2. The system automatically matches detected fields with your profile data
3. Matched fields are filled with **blue text** (from your profile)
4. Unmatched fields are filled with **gray placeholders** (`___________`)

### 3. Smart Field Matching

The system uses intelligent matching to map form fields to your profile:

**Example Mappings:**
- "First Name" → `first_name`
- "Phone" → `phone_mobile`
- "Email Address" → `email`
- "Street Address" → `street_address_1`
- "DOB" → `date_of_birth`
- "SSN" → `ssn`

The matching algorithm handles:
- Different naming conventions (e.g., "fname", "first_name", "given name")
- Partial matches (e.g., "phone number" matches "phone")
- Common abbreviations (e.g., "DOB" for "date of birth")
- Full name composition (combines first, middle, and last names when needed)

## Using the Master Profile

### Accessing Your Profile

- **From Main App**: Click the green **"👤 Profile"** button
- **Direct URL**: Navigate to `/static/profile.html`

### Navigation

- **Form Filler ← → Profile**: Easy navigation between pages
- **Logout**: Available from both pages

### Saving Your Profile

- Fill in any fields you want (all fields are optional)
- Click **"💾 Save Profile"** to save all non-empty fields
- The system shows how many fields were saved successfully
- Your profile is automatically loaded when you return

### Viewing Profile Status

The profile page displays:
- Your email address
- Number of saved fields
- Success/error messages
- Loading indicators

## API Endpoints

### Get Profile Data
```
GET /api/users/{user_id}/info/dict
Authorization: Bearer {token}
```

Returns profile data as a simple dictionary:
```json
{
  "user_id": "uuid",
  "data": {
    "first_name": "John",
    "last_name": "Doe",
    "email": "john@example.com",
    ...
  }
}
```

### Save Individual Field
```
POST /api/users/{user_id}/info
Authorization: Bearer {token}
Content-Type: application/json

{
  "field_name": "first_name",
  "field_value": "John",
  "category": "personal"
}
```

### Bulk Save Profile
```
POST /api/users/{user_id}/info/bulk
Authorization: Bearer {token}
Content-Type: application/json

{
  "first_name": "John",
  "last_name": "Doe",
  "email": "john@example.com",
  ...
}
```

## Visual Feedback

When viewing a filled form:

- **🔵 Blue text**: Data from your Master Profile
- **⚪ Gray text**: Placeholder for fields not in your profile
- **Fields detected**: All fillable fields are identified and filled

## Privacy & Security

- ✅ All profile data is stored securely in Supabase
- ✅ Data is encrypted at rest and in transit
- ✅ Users can only access their own profile data
- ✅ Authentication required for all profile operations
- ✅ No profile data is shared between users

## Tips for Best Results

1. **Complete Your Profile**: The more fields you fill, the more forms can be auto-filled
2. **Use Standard Formats**: 
   - Dates: YYYY-MM-DD
   - Phone: (XXX) XXX-XXXX
   - SSN: XXX-XX-XXXX
3. **Update Regularly**: Keep your profile current
4. **Check Filled Forms**: Review auto-filled forms before submission
5. **Add Missing Fields**: If a form has fields not in your profile, those will show as placeholders

## Extending the Profile

To add new fields to the Master Profile:

1. **Update HTML** (`static/profile.html`): Add new input field
2. **Update Field Mappings** (`main.py`): Add mapping to `FIELD_MAPPINGS`
3. **Update Categories** (`static/profile.js`): Add to `getCategoryForField()`

## Troubleshooting

### Profile Not Loading
- Ensure you're logged in
- Check browser console for errors
- Try refreshing the page

### Fields Not Auto-Filling
- Verify the field exists in your profile
- Check if field names match (see FIELD_MAPPINGS in code)
- Some forms may use non-standard field names

### Save Failed
- Check your internet connection
- Verify you're still logged in
- Try saving again

## Future Enhancements

Potential improvements:
- Export/import profile data
- Multiple profiles (personal, business, etc.)
- Custom field mappings per form
- Form templates
- Batch form processing
- Profile sharing (with permissions)

## Support

For issues or questions:
1. Check this guide
2. Review the API documentation
3. Check browser console for errors
4. Contact support with error details


