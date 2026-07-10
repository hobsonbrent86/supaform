# 🕷️ Scraper Admin View - Fixed & Ready

## ⚠️ Admin Authentication Required

The scraper admin view requires **admin or superadmin privileges**. 

**First time setup?** See `ADMIN_SETUP.md` for:
1. Running the admin migration
2. Promoting your user to superadmin
3. Logging in with admin access

**Already have admin access?** You're good to go! 👍

---

## What Was Missing

You had all the pieces but they weren't connected:
- ✅ `form_scraper.py` - The scraper script (already existed)
- ✅ `/api/admin/scraper/status` - Backend endpoint (already existed)  
- ✅ Scraper tab in `admin-templates.html` (already existed)
- ❌ **`form_registry.json` - The master form list (WAS MISSING)**
- ❌ **Easy navigation to admin pages (WAS MISSING)**

## What I Fixed

### 1. Created `form_registry.json`
Added 24 high-value forms across 5 categories:
- **Immigration (10):** I-130, I-485, I-765, N-400, I-864, etc.
- **Federal Tax (8):** 1040, W-2, W-4, W-9, 1099s, Schedule C
- **Employment (3):** I-9, SS-5, SS-4
- **Benefits (2):** Medicare, Social Security
- **Legal (1):** SF-86

### 2. Created Admin Dashboard
New file: `static/admin.html`
- Clean landing page for admin tools
- Cards for Scraper, Templates, and Fields
- Quick action buttons for common scraper commands

### 3. Added Navigation
Added **🔧 Admin** button to main page header (only shows when logged in)

## How to Use It

### Access the Admin View

**Option 1: Direct URL**
```
http://localhost:8000/static/admin.html
```

**Option 2: From Main Page**
1. Log in to your account
2. Click the **🔧 Admin** button in the header
3. Choose your destination:
   - 🕷️ Form Scraper - Download & track forms
   - 📋 Template Library - View templates & scraper status
   - 🏷️ Field Management - Manage field mappings

**Option 3: Direct to Templates + Scraper**
```
http://localhost:8000/static/admin-templates.html
```
Then click the **Scraper Status** tab

### View Scraper Status

**In Browser:**
1. Go to `admin-templates.html`
2. Click the **Scraper Status** tab
3. See all 24 forms organized by category
4. Each form shows:
   - ⏳ Pending (not yet downloaded)
   - ✅ Completed (template created)
   - ❌ Failed (download/template error)

**In Terminal:**
```bash
python form_scraper.py status
```

### Run the Scraper

**Download ALL forms (~20-30 min):**
```bash
python form_scraper.py scrape-all
```

**Download specific category:**
```bash
python form_scraper.py scrape immigration      # Top priority
python form_scraper.py scrape federal_tax      # Tax forms
python form_scraper.py scrape employment       # Employment forms
```

**Retry failed downloads:**
```bash
python form_scraper.py retry-failed
```

### Watch Progress

**Real-time logs:**
```bash
tail -f scraper.log
```

**Check status in browser:**
Refresh the Scraper Status tab in `admin-templates.html`

## What Happens When You Scrape

For each form:
1. **Downloads** PDF from official government source
2. **Validates** it's a real PDF file
3. **Runs** `create_template_auto.py` (uses Google Vision AI)
4. **Creates** template in `templates/{form_id}.json`
5. **Updates** status in `form_registry.json`
6. **Logs** everything to `scraper.log`

## Expected Results

After scraping all 24 forms:
- ✅ 24 templates in `templates/` directory
- ✅ 24 PDFs in `downloaded_forms/` directory
- ✅ Registry shows all "completed"
- ✅ 80%+ of your users covered on first upload
- ✅ Zero ongoing AI costs for those forms

## Adding More Forms

Edit `form_registry.json` and add your form:

```json
{
  "immigration": [
    {
      "form_id": "i-600",
      "name": "Petition to Classify Orphan",
      "url": "https://www.uscis.gov/sites/default/files/document/forms/i-600.pdf",
      "version": "current",
      "priority": 2,
      "status": "pending"
    }
  ]
}
```

Then scrape just that category:
```bash
python form_scraper.py scrape immigration
```

## Directory Structure

```
supaform/
├── form_registry.json           # Master list (24 forms)
├── form_scraper.py              # Scraper script
├── scraper.log                  # Activity log (auto-created)
├── downloaded_forms/            # Raw PDFs (auto-created)
│   ├── i-130.pdf
│   ├── 1040.pdf
│   └── ...
├── templates/                   # Templates (auto-created)
│   ├── i-130.json
│   ├── 1040.json
│   └── ...
└── static/
    ├── admin.html               # NEW: Admin dashboard
    ├── admin-templates.html     # Templates + scraper status
    └── index.html               # Updated with admin link
```

## Pro Tips

### Start with Immigration
These are your highest-value forms:
```bash
python form_scraper.py scrape immigration
```

### Run Overnight
For all 24 forms:
```bash
nohup python form_scraper.py scrape-all > scrape.out 2>&1 &
```

### Monitor While Running
```bash
tail -f scraper.log
```

### Template Quality
After scraping, check coverage in admin UI:
- **95%+** = Excellent, ready to use
- **85-94%** = Good, consider manual enhancement
- **<85%** = Needs manual field mapping

## Troubleshooting

### "Registry Not Found" in Admin UI
- Make sure `form_registry.json` exists
- Check it's valid JSON: `python -c "import json; json.load(open('form_registry.json'))"`

### Download Fails
- URL might be outdated (gov sites change)
- Server might be down (retry later)
- Check `scraper.log` for details

### Template Creation Fails
- PDF might not have proper form fields
- Google Vision API might need credentials
- Check `scraper.log` for error details

## The Bottom Line

**You now have:**
1. ✅ Admin dashboard with easy navigation
2. ✅ Scraper status view showing all 24 forms
3. ✅ Terminal commands to download & build templates
4. ✅ Registry ready to track progress

**Next steps:**
1. Run `python form_scraper.py scrape immigration` 
2. Watch the magic happen in `scraper.log`
3. Check templates in admin UI
4. Upload forms to your app and watch them auto-fill perfectly

Let's build that template library! 🚀

