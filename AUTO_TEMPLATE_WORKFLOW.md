# 🤖 Auto Template Workflow
## The Hybrid Approach: Document AI + Manual Refinement

This guide explains how to create **perfect templates** using the best of both worlds:
1. **Google Document AI** for automated field detection
2. **Visual Editor** for manual refinement

---

## 🎯 Why This Approach Kicks Ass

### **❌ Old Way (100% Manual)**
- Draw every field box by hand
- Type every field name
- Takes forever for large forms
- Error-prone and tedious

### **✅ New Way (Hybrid Auto + Manual)**
- Document AI detects 70-90% of fields automatically
- Get coordinates, types, and labels in seconds
- Manual editor fixes the remaining 10-30%
- Fast, accurate, and scalable

---

## 📋 Workflow

### **Step 1: Auto-Detection**
```bash
# For a single PDF
python create_template_auto.py downloaded_forms/w-4.pdf w-4

# Or scrape + auto-create in bulk
python form_scraper.py scrape-all
```

**What happens:**
- Document AI processes the PDF
- Detects form fields with coordinates
- Extracts field labels
- Guesses field types (text, checkbox, date, etc.)
- Auto-maps common fields (first_name, email, ssn, etc.)
- Saves template with coverage stats

**Output:**
```
🤖 Auto-detecting fields in w-4.pdf...
✅ Detected 42 fields

✅ Template saved: templates/w-4.json
   📊 Coverage: 65.5%
   📝 Fields: 42
   ✓ Mapped: 27
   ⚠️  Unmapped: 15

🎨 Refine in visual editor:
   http://localhost:8000/static/template-editor-manual.html?form_id=w-4
```

### **Step 2: Manual Refinement**

Open the visual editor link and:

1. **Review Auto-Detected Fields**
   - Green boxes = mapped correctly ✅
   - Red boxes = need mapping ❌
   - Check for accuracy

2. **Fix Incorrect Mappings**
   - Click field in sidebar
   - Search for correct profile field
   - Or create new field name

3. **Add Missing Fields**
   - Switch to draw mode
   - Click-and-drag to mark missing fields
   - Map them to profile fields

4. **Remove Bad Detections**
   - Delete fields that aren't actually form fields
   - (Coming soon: delete button)

5. **Save Template**
   - Click "💾 Save Template"
   - Template is now production-ready!

---

## 🔧 How It Works

### **Document AI Detection**

```python
# Processes PDF with Google Document AI
# Returns form fields with:
{
  "form_field_name": "First Name",
  "profile_field": "applicant.first_name",  # Auto-mapped!
  "page": 1,
  "type": "text",
  "bbox": {
    "x": 120.5,
    "y": 680.2,
    "width": 200.0,
    "height": 20.0
  },
  "confidence": 0.95,
  "auto_detected": true
}
```

### **Auto-Mapping Logic**

The system automatically maps common fields:

| Field Name on PDF | Auto-Mapped To |
|-------------------|----------------|
| "First Name" | `applicant.first_name` |
| "Email" | `applicant.email` |
| "SSN" | `applicant.ssn` |
| "Date of Birth" | `applicant.date_of_birth` |
| "Street Address" | `applicant.street_address_1` |
| "City" | `applicant.city` |
| "State" | `applicant.state` |
| "Zip Code" | `applicant.zip_code` |

Plus many more! See `create_template_auto.py` for full list.

### **Field Type Detection**

Automatically guesses field types:

- `date` - if name contains "date", "birth", "dob"
- `email` - if name contains "email", "e-mail"
- `phone` - if name contains "phone", "tel", "cell"
- `ssn` - if name contains "ssn", "social security"
- `checkbox` - if name contains "check", "box"
- `currency` - if name contains "amount", "income", "$"
- `signature` - if name contains "sign", "signature"
- `text` - default for everything else

---

## 🎯 Expected Coverage

After auto-detection:

| Form Type | Expected Auto Coverage | Manual Work Needed |
|-----------|------------------------|---------------------|
| **Government Forms** | 60-80% | Fix generic field names (f1_01, etc.) |
| **Tax Forms (W-4, 1040)** | 50-70% | Add calculated fields, fix boxes |
| **Immigration Forms** | 70-90% | High quality, minimal fixes |
| **Employment Forms** | 60-80% | Good detection, check signatures |
| **Image Forms** | 0-40% | May need more manual work |

**Goal:** Get to 95-100% coverage after manual refinement.

---

## 🚀 Bulk Template Creation

### **Create Templates for All Forms:**

```bash
# Start the scraper
python form_scraper.py scrape-all

# It will:
# 1. Download all PDFs from form_registry.json
# 2. Run Document AI on each one
# 3. Create templates with auto-detection
# 4. Mark as "needs_review"
```

### **Review Queue:**

```bash
# See which templates need review
python form_scraper.py status

# Output:
# ✅ Completed: 15
# ⚠️  Needs Review: 8
# ❌ Failed: 2
```

### **Refine Each Template:**

1. Open templates page: `http://localhost:8000/static/templates.html`
2. Filter by "Needs Review"
3. Click "Edit" on each form
4. Refine in visual editor
5. Save
6. Repeat

---

## 💡 Pro Tips

### **For Best Auto-Detection:**
- Use **high-quality PDFs** (not scanned images)
- **Native PDF forms** work best (with AcroForm fields)
- Avoid **heavily formatted** or **multi-column** layouts

### **When to Use Manual Mode:**
- **Scanned images** (Document AI can't read native fields)
- **Custom forms** with non-standard layouts
- **Fine-tuning** specific field boundaries

### **Speed Up Workflow:**
- Auto-create all templates first (batch mode)
- Sort by coverage % (fix high coverage first)
- Use keyboard shortcuts in editor (coming soon)
- Create reusable field names (employer.*, spouse.*, etc.)

---

## 🎨 Visual Editor Features

### **Search & Create Fields**
- Type to search existing profile fields
- Create new fields on-the-fly
- Auto-suggests categories

### **Field Types**
- 12 common types built-in
- Add custom types
- Auto-assigns based on name

### **Visual Feedback**
- 🟢 Green = mapped
- 🔴 Red = unmapped
- Click to highlight
- Multi-page support

---

## 🔥 The Bottom Line

This hybrid approach gives you:
- ⚡ **Speed** - 70-90% automated
- 🎯 **Accuracy** - AI + human verification
- 📈 **Scalability** - process hundreds of forms
- 💪 **Flexibility** - fix what AI misses
- 🚀 **Production Quality** - 95-100% coverage

**No more tedious manual work. No more missing fields. Just perfect templates.**

Let's fuckin' go! 🔥

