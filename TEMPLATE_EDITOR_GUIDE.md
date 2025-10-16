# ✏️ Web-Based Template Editor - User Guide

## 🎯 **Answer to Your Question**

### "Where do I edit/add/label/map fields in relation to templates?"

**Answer:** You now have **TWO ways** to edit templates:

### Option 1: Web Interface (New! 🎉)
```
1. Go to Template Library: http://localhost:8000/static/templates.html
2. Click "✏️ Edit" button on any template card
3. Edit fields in the browser
4. Click "Save Changes"
```

### Option 2: Command Line (Original)
```bash
python3 template_optimizer.py enhance templates/w-4-enhanced.json downloaded_forms/w-4.pdf
```

---

## 🌐 **Using the Web Editor**

### Step 1: Access the Editor

**From Template Library:**
- Open: http://localhost:8000/static/templates.html
- Click **"✏️ Edit"** on any template card (e.g., W-4-ENHANCED)

**Direct Link:**
- Go to: `http://localhost:8000/static/template-editor.html?form_id=w-4-enhanced`

### Step 2: What You'll See

**Dashboard Stats:**
- Total Fields (29)
- Mapped (0)
- Unmapped (29)
- Coverage (3.4%)

**Action Buttons:**
- 💾 **Save Changes** - Saves your mappings
- 🤖 **Auto-Suggest All** - AI suggests mappings
- 📋 **Show Profile Fields** - Reference guide
- 🗑️ **Clear All** - Reset all mappings

**Filters:**
- **Status Filter** - Show All/Mapped/Unmapped
- **Page Filter** - Filter by page number
- **Search** - Find specific fields

### Step 3: Edit Fields

**For Each Field Row:**
- **Page** - Which page the field is on
- **Field Name** - AcroForm field name (from PDF)
- **Type** - Field type (text, checkbox, etc.)
- **Profile Mapping** - *This is where you map it!*
- **Status** - Mapped or Unmapped

**To Map a Field:**
1. Click in the "Profile Mapping" input box
2. Type the profile field (e.g., `applicant.first_name`)
3. Field turns green when mapped
4. Status changes to ✅ Mapped

**Autocomplete Help:**
As you type, you'll see suggestions:
- `applicant.first_name`
- `applicant.last_name`
- etc.

### Step 4: Use Features

#### 🤖 Auto-Suggest
Click **"🤖 Auto-Suggest All"** to let AI map fields automatically based on field names.

**What it does:**
- Scans all field names
- Matches patterns (firstname → applicant.first_name)
- Only maps unmapped fields
- You review and save

#### 📋 Profile Fields Reference
Click **"📋 Show Profile Fields"** to see available fields:

**Applicant Fields:**
- applicant.first_name
- applicant.last_name
- applicant.date_of_birth
- applicant.ssn
- applicant.email
- etc.

**Other Categories:**
- spouse.*
- employer.*
- tax.*

**Pro Tip:** Click any field in the list to copy it!

#### Bulk Editing
1. Check boxes next to multiple fields
2. Click "Map Selected" in bulk actions bar
3. Enter profile field for all selected
4. All checked fields get mapped at once

### Step 5: Save Your Work

Click **"💾 Save Changes"** button.

**What happens:**
- Creates backup (templates/w-4-enhanced.backup.json)
- Saves updated template
- Recalculates coverage
- Shows "✅ Changes Saved!" notification

**Important:** Changes don't save automatically - you must click Save!

---

## 📝 **Example: Mapping W-4 Fields**

### Before (0% Coverage):
All 29 fields unmapped, red status badges.

### Step-by-Step Mapping:

**Field 1:**
- **Field Name:** `topmostSubform[0].Page1[0].Step1a[0].f1_01[0]`
- **You see it's on:** Page 1
- **You know from PDF:** This is "First name" field
- **You map it to:** `applicant.first_name`
- **Status:** ✅ Mapped (turns green)

**Field 2:**
- **Field Name:** `topmostSubform[0].Page1[0].Step1a[0].f1_02[0]`
- **From PDF:** "Last name" field
- **Map to:** `applicant.last_name`

**Field 3:**
- **Field Name:** `topmostSubform[0].Page1[0].Step1a[0].f1_03[0]`
- **From PDF:** "Middle initial"
- **Map to:** `applicant.middle_name`

Continue for all 29 fields...

### After (100% Coverage):
All fields green, ready for production!

---

## 🎯 **Best Practices**

### Do:
✅ **Open the PDF** while editing - see what each field actually is  
✅ **Use Auto-Suggest first** - let AI do the easy ones  
✅ **Save frequently** - don't lose your work  
✅ **Use Search/Filter** - find fields quickly in large templates  
✅ **Check coverage** - aim for 95%+ before going live  

### Don't:
❌ **Don't guess mappings** - check the PDF to be sure  
❌ **Don't forget to save** - changes aren't automatic  
❌ **Don't map optional fields** - leave irrelevant fields unmapped  
❌ **Don't use wrong categories** - applicant fields ≠ spouse fields  

---

## 🔥 **Power User Tips**

### Tip 1: Side-by-Side Workflow
```
Left screen: PDF of form (w-4.pdf)
Right screen: Template editor
```
Look at PDF, map fields directly.

### Tip 2: Bulk Operations
For forms with repeated patterns:
1. Find all "checkbox" type fields
2. Select them all
3. Bulk map to appropriate profile field

### Tip 3: Use Filters Smartly
```
1. Filter: "Unmapped Only"
2. Work through unmapped fields
3. Filter: "Page 1"
4. Map all Page 1 fields
5. Move to Page 2
```

### Tip 4: Copy-Paste Mappings
```
If fields are similar:
1. Map first field: applicant.first_name
2. Copy the mapping
3. Paste into similar fields (with modifications)
```

### Tip 5: Quality Check
Before saving:
```
1. Filter: "Mapped Only"
2. Scan through mappings
3. Look for typos (applicnt.first_name ❌)
4. Verify correct category (spouse vs applicant)
5. Save when confident
```

---

## 🚀 **Complete Workflow Example**

### Goal: Fix W-4-ENHANCED (Currently 3.4%)

#### Step 1: Open Editor
```
http://localhost:8000/static/templates.html
→ Click "Edit" on W-4-ENHANCED card
```

#### Step 2: Auto-Suggest
```
Click "🤖 Auto-Suggest All"
→ Gets you to maybe 20-30%
```

#### Step 3: Open PDF
```
Open downloaded_forms/w-4.pdf in another window
Look at Step 1(a) - see field labels
```

#### Step 4: Manual Mapping
```
For each unmapped field:
1. Find in PDF
2. Determine what it is
3. Map to correct profile field
4. Move to next
```

**Example mappings:**
```
f1_01 → applicant.first_name        (Step 1a)
f1_02 → applicant.last_name         (Step 1a)
f1_03 → applicant.middle_name       (Step 1a)
f1_04 → applicant.street_address_1  (Step 1a)
f1_05 → applicant.city              (Step 1a)
f1_06 → applicant.state             (Step 1a)
f1_07 → applicant.zip_code          (Step 1a)
c1_1[0] → tax.filing_single         (Step 1c checkbox)
c1_1[1] → tax.filing_married        (Step 1c checkbox)
c1_1[2] → tax.filing_head_household (Step 1c checkbox)
```

#### Step 5: Save & Verify
```
Click "💾 Save Changes"
→ Coverage jumps to 100%
→ Template ready for production
```

#### Step 6: Test
```
Upload W-4 through main app
→ Should auto-fill perfectly
```

---

## 📊 **What Gets Saved**

When you click Save, the template file updates:

**Before:**
```json
{
  "field_id": "field_1",
  "acroform_name": "f1_01",
  "profile_field": null,  ← Unmapped
  "page": 1
}
```

**After:**
```json
{
  "field_id": "field_1",
  "acroform_name": "f1_01",
  "profile_field": "applicant.first_name",  ← Mapped!
  "page": 1
}
```

**Metadata also updates:**
```json
{
  "metadata": {
    "coverage": 100.0,         ← Updated
    "mapped_fields": 29,       ← Updated
    "unmapped_fields": 0,      ← Updated
    "last_edited": "2024-10-15T22:30:00Z"  ← Timestamp
  }
}
```

---

## 🆘 **Troubleshooting**

### "Template format not editable"
**Problem:** Old template format (simple mappings)  
**Solution:** Recreate with enhanced creator:
```bash
python3 create_enhanced_template.py form.pdf form-id "Name" "version"
```

### "Changes not saving"
**Problem:** No write permissions  
**Solution:** Check file permissions:
```bash
chmod 644 templates/w-4-enhanced.json
```

### "Auto-suggest not working well"
**Problem:** Generic field names (f1_01, etc.)  
**Solution:** That's expected! Manual mapping required for generic names.

### "Can't find profile field"
**Problem:** Field doesn't exist in schema  
**Solution:** Click "📋 Show Profile Fields" to see all available fields

### "Coverage stuck at X%"
**Problem:** Some fields intentionally unmapped  
**Solution:** That's okay! Not every field needs mapping (decorative fields, instructions, etc.)

---

## 🎉 **Bottom Line**

### Where to Edit Templates:

**Web UI (Easiest):**
```
http://localhost:8000/static/templates.html
→ Click "Edit" button
→ Map fields visually
→ Save
```

**Command Line (Power Users):**
```bash
python3 template_optimizer.py enhance templates/form.json
```

### What You Can Do:

✅ **Add mappings** - Map unmapped fields  
✅ **Edit mappings** - Fix incorrect mappings  
✅ **Label fields** - Associate with profile fields  
✅ **Auto-suggest** - Let AI do the work  
✅ **Bulk operations** - Map multiple fields at once  
✅ **Save templates** - Persist changes  

### Result:

**Before:** W-4 with 3.4% coverage (unusable)  
**After:** W-4 with 100% coverage (perfect)

**Time investment:** 15-20 minutes to map 29 fields  
**Payoff:** Forever perfect for all users

---

**GO MAP SOME FUCKING FIELDS!** ✏️🎯

