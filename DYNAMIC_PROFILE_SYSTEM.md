# Dynamic Master Profile System

## Overview

The Master Profile is now **fully dynamic** and automatically expands as users upload new forms. No more hardcoded fields - the system intelligently discovers, normalizes, and maps form fields to a canonical schema.

## How It Works

### 1. Form Upload → Field Discovery
When a user uploads a form:
- AI detects all form fields (e.g., "First Name", "Given Name", "fname")
- Field mapper tries to match to existing canonical fields
- If no match found, OpenAI suggests a new canonical field
- New field is **automatically added** to the database

### 2. Field Normalization
All similar field variations map to ONE canonical field:
- "First Name" → `applicant.first_name`
- "Given Name" → `applicant.first_name`
- "fname" → `applicant.first_name`

This prevents duplicate data entry and keeps the profile clean.

### 3. Dynamic Master Profile UI
The profile page loads ALL canonical fields from the database:
- Fields grouped by category (Personal, Spouse, Employment, etc.)
- Auto-generated form inputs based on field type (text, date, email, phone)
- Shows field aliases so users know what variations it matches
- Highlights filled fields in blue

### 4. Auto-Fill Future Forms
When filling forms:
- Detected fields map to canonical names
- System looks up values in user's profile using canonical names
- Profile data auto-fills matched fields (blue text)
- Unmatched fields show placeholders (gray text)

## Architecture

### Database Schema
```sql
-- Canonical field definitions
fields (
  canonical_name TEXT    -- e.g., "applicant.first_name"
  display_name TEXT      -- e.g., "First Name"
  category TEXT          -- e.g., "applicant", "spouse"
  field_type TEXT        -- e.g., "text", "date", "phone"
  aliases TEXT[]         -- ["first name", "fname", "given name"]
  usage_count INTEGER    -- How often this field is used
)

-- User profile data (unchanged)
user_info (
  user_id UUID
  field_name TEXT        -- Canonical name
  field_value TEXT       -- User's data
  category TEXT
)

-- Discovery tracking
field_discoveries (
  detected_label TEXT    -- Raw label from form
  mapped_field_id UUID   -- Which canonical field it mapped to
  form_id UUID
  mapping_method TEXT    -- "exact", "alias", "fuzzy", "openai", "new"
)
```

### Key Components

**Backend (`main.py`):**
- `match_field_to_profile_with_mapper()` - Maps detected fields to canonical names
- Auto-adds new fields when OpenAI suggests them
- Three new API endpoints:
  - `GET /api/fields` - Get all canonical fields
  - `GET /api/fields/categories` - Get field categories
  - `GET /api/fields/{field_id}` - Get specific field

**Field Mapper (`field_mapper.py`):**
- 5 mapping strategies (exact, alias, fuzzy, OpenAI match, OpenAI suggest)
- Auto-creates canonical names for unknown fields
- Caches fields for performance
- Tracks all discoveries for learning

**Frontend (`profile.html` + `profile.js`):**
- Dynamically generates form sections from database
- Groups fields by category
- Shows field count per category
- Displays aliases for each field
- Auto-highlights filled fields

## Benefits

### For Users
✅ **No duplicate fields** - Similar fields merge into one input
✅ **Automatic expansion** - Upload a form, get new profile fields instantly
✅ **Smart matching** - System understands field variations
✅ **Visual feedback** - See what aliases each field matches
✅ **Fill once, use everywhere** - Enter data once, auto-fill all future forms

### For System
✅ **Self-learning** - Gets smarter with each form processed
✅ **Scalable** - Handles unlimited field types
✅ **Clean data** - Canonical schema prevents duplication
✅ **Trackable** - All discoveries logged for analysis
✅ **Maintainable** - No hardcoded field lists to update

## Code Reduction

**Removed:**
- ~400 lines of hardcoded profile HTML
- ~70 lines of redundant profile expansion logic
- Old `profile_expander` dependency
- Old `openai_field_mapper` import
- Hardcoded `FIELD_MAPPINGS` dictionary (legacy fallback only)

**Added:**
- ~100 lines of dynamic field rendering
- ~150 lines of API endpoints
- Field auto-addition logic (~25 lines)

**Net result:** Cleaner, more maintainable codebase with MORE functionality.

## Usage Example

### Before (Hardcoded System)
1. User uploads I-130 form with "Alien Registration Number"
2. Field doesn't exist in hardcoded profile → Shows placeholder
3. Developer must manually add field to profile.html
4. User must reload page to see new field

### After (Dynamic System)
1. User uploads I-130 form with "Alien Registration Number"
2. Field mapper: "Hmm, no match for 'Alien Registration Number'"
3. OpenAI: "This should be `applicant.alien_number` (type: text, category: applicant)"
4. System: **Auto-adds to database** with aliases
5. User refreshes profile → **Field appears automatically**
6. User fills it in → Auto-fills on all future I-130 forms

## Migration Notes

- Existing profile data works as-is (backward compatible)
- Old hardcoded fields now stored in `fields` table (migration 004)
- New forms automatically discover and add missing fields
- Users don't need to do anything - system handles everything

## Future Enhancements

1. **User-driven aliases** - Let users add custom aliases to fields
2. **Field confidence scores** - Show which mappings are uncertain
3. **Bulk field management** - Admin UI to merge/split fields
4. **Export/import** - Move profile data between accounts
5. **Smart defaults** - Pre-fill fields based on similar users (with permission)

## Files Modified

### Core Logic
- `main.py` - Added auto-field-addition, new endpoints, removed bloat
- `field_mapper.py` - Already existed, now fully integrated

### Frontend
- `static/profile.html` - Completely rewritten for dynamic rendering
- `static/profile.js` - Completely rewritten for dynamic loading

### Database
- Migration 004 already had `fields` table
- Migration 005 already had helper functions
- No new migrations needed!

## Testing

To test the new system:

```bash
# 1. Start server
python main.py

# 2. Login and upload a form with unique fields
# Example: Upload a passport application with "Passport Country"

# 3. Check logs - should see:
# "💡 Auto-adding new field to database: applicant.passport_country"
# "✅ New field added: applicant.passport_country"

# 4. Go to profile page
# Should see new "Passport Country" field under Personal Information

# 5. Fill it in and save

# 6. Upload another passport application
# Field should auto-fill with blue text
```

## Summary

You now have a **badass self-learning form system** that:
- Discovers fields automatically
- Normalizes similar fields intelligently
- Expands the Master Profile dynamically
- Reduces code bloat significantly
- Provides better UX for users

No more manually adding fields. The system learns and grows on its own! 🚀

