# Field Mapping System Guide

## Overview

The Field Mapping System is an intelligent solution for normalizing and standardizing form field names across different forms. Instead of creating duplicate field variations in the `user_info` table (like `first_name`, `fname`, `given_name`), the system maps all variations to a single canonical field name.

## Key Features

### 1. **Canonical Field Names**
Fields follow a hierarchical naming convention:
```
category.field_name
```

Examples:
- `applicant.first_name` - Applicant's first name
- `spouse.first_name` - Spouse's first name  
- `child.date_of_birth` - Child's date of birth
- `employment.company_name` - Employer name

### 2. **Categories**
Fields are organized into categories for better organization:

- **applicant** - Main applicant's personal information
- **spouse** - Spouse information
- **child** - Child/dependent information
- **employment** - Employment/work information
- **emergency_contact** - Emergency contact details
- **medical** - Medical/health information
- **education** - Educational background
- **documents** - ID documents (passport, license, etc.)

### 3. **Aliases**
Each canonical field can have multiple aliases/variations:

Example for `applicant.first_name`:
- Aliases: `["first name", "first", "fname", "given name", "name"]`

This means when the system detects any of these labels on a form, it maps to `applicant.first_name`.

### 4. **Intelligent Mapping**
The system uses multiple strategies to map detected fields:

1. **Exact Match** - Direct match with canonical name
2. **Alias Match** - Match against stored aliases
3. **Fuzzy Match** - Substring/containment matching
4. **OpenAI Match** - AI-powered intelligent matching
5. **New Field Suggestion** - AI suggests new fields for unmapped labels

### 5. **Discovery Tracking**
Every field detection is tracked in the `field_discoveries` table:
- Detected label
- Mapped canonical field (if mapped)
- Confidence score
- Mapping method used
- Form and user context

## Database Schema

### `fields` Table
```sql
- id: UUID (Primary Key)
- canonical_name: TEXT (Unique) - e.g., "applicant.first_name"
- display_name: TEXT - e.g., "First Name"
- category: TEXT - e.g., "applicant"
- field_type: TEXT - e.g., "text", "date", "phone", "email"
- aliases: TEXT[] - Array of variations
- description: TEXT - Field description
- confidence: FLOAT - Auto-discovery confidence (0-1)
- is_active: BOOLEAN - Whether field is active
- usage_count: INTEGER - How many times used
- metadata: JSONB - Additional properties
- created_at, updated_at: TIMESTAMP
```

### `field_discoveries` Table
```sql
- id: UUID (Primary Key)
- detected_label: TEXT - Raw label from form
- mapped_field_id: UUID - FK to fields table
- form_id: UUID - FK to forms table
- user_id: UUID - FK to users table
- mapping_confidence: FLOAT - Confidence score
- mapping_method: TEXT - "exact", "alias", "fuzzy", "openai", "new"
- is_verified: BOOLEAN - Manual verification flag
- created_at: TIMESTAMP
```

## Usage Examples

### Python API

```python
from field_mapper import field_mapper

# Map a single field
mapping = await field_mapper.map_field("First Name")
# Returns: FieldMapping(
#   canonical_name="applicant.first_name",
#   display_name="First Name",
#   category="applicant",
#   field_type="text",
#   confidence=0.95,
#   method="alias"
# )

# Map multiple fields
labels = ["First Name", "Email Address", "Phone Number"]
mappings = await field_mapper.map_fields_batch(labels)

# Add a new field
await field_mapper.add_field(
    canonical_name="applicant.passport_country",
    display_name="Passport Country",
    category="applicant",
    field_type="text",
    aliases=["passport country", "country of passport"],
    description="Country that issued passport"
)

# Add an alias to existing field
await field_mapper.add_alias_to_field(
    field_id="uuid-here",
    new_alias="given name"
)
```

### REST API Endpoints

#### Get All Fields
```http
GET /api/fields
GET /api/fields?category=applicant
GET /api/fields?active_only=true
```

Response:
```json
{
  "success": true,
  "count": 50,
  "fields": [
    {
      "id": "uuid",
      "canonical_name": "applicant.first_name",
      "display_name": "First Name",
      "category": "applicant",
      "field_type": "text",
      "aliases": ["first name", "first", "fname"],
      "usage_count": 150
    }
  ]
}
```

#### Get Field Categories
```http
GET /api/fields/categories
```

Response:
```json
{
  "success": true,
  "categories": ["applicant", "spouse", "child", "employment", "medical"]
}
```

#### Map a Field Label
```http
POST /api/fields/map
Content-Type: application/json

{
  "detected_label": "Given Name",
  "suggest_new": true
}
```

Response:
```json
{
  "success": true,
  "mapping": {
    "detected_label": "Given Name",
    "canonical_name": "applicant.first_name",
    "display_name": "First Name",
    "category": "applicant",
    "field_type": "text",
    "confidence": 0.95,
    "method": "alias"
  }
}
```

#### Get Top Used Fields
```http
GET /api/fields/top?limit=20
```

#### Get Unmapped Discoveries
```http
GET /api/fields/unmapped?limit=50
```

Response shows field labels that couldn't be mapped (for review):
```json
{
  "success": true,
  "count": 5,
  "unmapped_fields": [
    {
      "detected_label": "Mother's Maiden Name",
      "occurrence_count": 12,
      "latest_detection": "2025-10-14T10:30:00Z"
    }
  ]
}
```

#### Create New Field
```http
POST /api/fields
Authorization: Bearer <token>
Content-Type: application/json

{
  "canonical_name": "applicant.mothers_maiden_name",
  "display_name": "Mother's Maiden Name",
  "category": "applicant",
  "field_type": "text",
  "aliases": ["mother's maiden name", "mothers maiden name", "maiden name of mother"],
  "description": "Mother's surname before marriage",
  "confidence": 1.0
}
```

#### Add Alias to Field
```http
POST /api/fields/add-alias
Authorization: Bearer <token>
Content-Type: application/json

{
  "field_id": "uuid-here",
  "new_alias": "mom's maiden name"
}
```

## Integration with Form Processing

The field mapping system is automatically integrated into the form processing workflow:

```python
# When filling a form
@app.post("/api/fill-form")
async def fill_form(file: UploadFile, current_user: Dict):
    # 1. Detect fields from form
    detected_fields = detector.detect_all_strategies(image_content)
    
    # 2. Load user profile (using canonical names)
    profile_data = await db.get_user_info_as_dict(user_id)
    # Returns: {"applicant.first_name": "John", "applicant.email": "john@example.com"}
    
    # 3. Map and fill fields
    for field in detected_fields:
        # This automatically uses field mapper
        value, mapping = await match_field_to_profile_with_mapper(
            field.label,
            profile_data,
            form_id=form_id,
            user_id=user_id
        )
        # Tracks discovery and maps to canonical field
```

## Benefits

### 1. **Reduced Data Duplication**
Without field mapping:
```
user_info:
  - first_name: "John"
  - fname: "John"  
  - given_name: "John"
  - first: "John"
```

With field mapping:
```
user_info:
  - applicant.first_name: "John"

fields:
  - canonical: "applicant.first_name"
    aliases: ["first_name", "fname", "given_name", "first"]
```

### 2. **Context-Aware Fields**
Different contexts for the same type of information:
```
- applicant.first_name: "John"
- spouse.first_name: "Jane"
- child.first_name: "Jimmy"
```

### 3. **Continuous Learning**
The system learns new field variations over time:
- Tracks all discoveries
- Identifies patterns in unmapped fields
- Uses AI to suggest mappings
- Builds a better knowledge base

### 4. **Better Form Matching**
More accurate field matching because:
- AI understands context and intent
- Aliases capture common variations
- Fuzzy matching handles typos
- Categories help disambiguate

## Field Naming Convention

### Format
```
<category>.<field_name>
```

### Rules
1. Use `snake_case` for field names
2. Choose descriptive but concise names
3. Use singular form unless naturally plural
4. Category should reflect the entity/context

### Examples

✅ Good:
- `applicant.first_name`
- `spouse.date_of_birth`
- `employment.company_name`
- `medical.blood_type`

❌ Bad:
- `firstName` (not snake_case)
- `applicantFirstName` (no category separation)
- `applicant.fn` (too abbreviated)
- `personal.name` (vague category)

## Migration and Setup

### 1. Run Migrations
```bash
# Apply migrations in order
psql $DATABASE_URL -f migrations/004_create_fields_table.sql
psql $DATABASE_URL -f migrations/005_field_helper_functions.sql
```

### 2. Verify Setup
```sql
-- Check fields table
SELECT COUNT(*) FROM fields WHERE is_active = true;
-- Should return ~50+ initial fields

-- Check categories
SELECT DISTINCT category FROM fields ORDER BY category;
```

### 3. Test Mapping
```bash
# Test the field mapper
python -c "
import asyncio
from field_mapper import field_mapper

async def test():
    mapping = await field_mapper.map_field('First Name')
    print(mapping)

asyncio.run(test())
"
```

## Monitoring and Maintenance

### View Usage Statistics
```sql
-- Top 20 most used fields
SELECT * FROM get_top_fields(20);

-- Unmapped discoveries (need review)
SELECT * FROM get_unmapped_discoveries(50);
```

### Review and Add Mappings
```python
# Get unmapped discoveries
unmapped = await db.get_unmapped_discoveries(limit=50)

# For common unmapped labels, add as aliases
for item in unmapped:
    if item["occurrence_count"] > 5:
        # Find similar field or create new one
        mapping = await field_mapper.map_field(item["detected_label"])
        if mapping and mapping.method == "fuzzy":
            # Add as alias to improve future matches
            await field_mapper.add_alias_to_field(
                mapping.field_id,
                item["detected_label"]
            )
```

### Periodic Cleanup
```sql
-- Find fields with no usage
SELECT * FROM fields 
WHERE usage_count = 0 
AND created_at < NOW() - INTERVAL '30 days'
AND confidence < 0.8;

-- These might be auto-suggested fields that never matched
-- Consider deactivating: UPDATE fields SET is_active = false WHERE id = ?
```

## Advanced Features

### Custom Field Types
The `field_type` field helps with validation and formatting:
- `text` - Plain text
- `date` - Date values (format: YYYY-MM-DD)
- `phone` - Phone numbers
- `email` - Email addresses
- `address` - Street addresses
- `number` - Numeric values
- `boolean` - Yes/No, True/False

### Metadata
Use the `metadata` JSONB field for additional properties:
```json
{
  "validation": {
    "pattern": "^[A-Z]{2}[0-9]{7}$",
    "min_length": 9,
    "max_length": 9
  },
  "formatting": {
    "mask": "XX-0000000"
  },
  "help_text": "Format: XX-1234567"
}
```

### Field Groups
Create logical groupings using metadata:
```json
{
  "group": "name_fields",
  "order": 1
}
```

## Troubleshooting

### Issue: Fields not mapping correctly
**Solution:** Check aliases and add missing variations
```python
# Check current aliases
field = await db.get_field_by_canonical_name("applicant.first_name")
print(field["aliases"])

# Add missing alias
await field_mapper.add_alias_to_field(field["id"], "given name")
```

### Issue: Too many unmapped fields
**Solution:** Batch process with OpenAI
```python
unmapped = await db.get_unmapped_discoveries(limit=100)
for item in unmapped:
    mapping = await field_mapper.map_field(item["detected_label"], suggest_new=True)
    if mapping:
        print(f"Suggested: {item['detected_label']} → {mapping.canonical_name}")
        # Review and approve manually
```

### Issue: Duplicate canonical names
**Solution:** Use more specific categories or field names
```
Bad:  applicant.name, spouse.name
Good: applicant.first_name, spouse.first_name
```

## Best Practices

1. **Regular Review** - Check unmapped discoveries weekly
2. **Consistent Naming** - Follow the naming convention strictly
3. **Add Aliases Liberally** - Better to have too many than too few
4. **Use Categories** - Always categorize for context
5. **Track Confidence** - Low confidence fields need review
6. **Verify AI Suggestions** - Don't auto-accept new fields without review
7. **Document Fields** - Use the description field generously

## Future Enhancements

Planned features:
- [ ] Field relationships (e.g., city/state/zip grouping)
- [ ] Multi-language support for aliases
- [ ] Auto-merge similar fields
- [ ] Field validation rules
- [ ] Bulk import/export of field definitions
- [ ] Visual field mapping UI
- [ ] Machine learning model training on discoveries

---

## Quick Reference

### Common Tasks

**Map a field:**
```python
mapping = await field_mapper.map_field("First Name")
```

**Get all fields:**
```python
fields = await db.get_all_fields()
```

**Add new field:**
```python
await field_mapper.add_field(
    canonical_name="category.field",
    display_name="Display Name",
    category="category",
    field_type="text",
    aliases=["alias1", "alias2"]
)
```

**View unmapped:**
```sql
SELECT * FROM get_unmapped_discoveries(50);
```

**Top fields:**
```sql
SELECT * FROM get_top_fields(20);
```

