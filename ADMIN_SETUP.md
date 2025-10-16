# 🔒 Admin Setup Guide
## Secure Template Management System

This guide explains how to set up and use the **admin-only template management system**.

---

## 🎯 **Architecture Overview**

### **Client-Facing System** (`/api/process-form`)
- **Public access**
- Seamless form filling experience
- Templates used automatically if available
- Falls back to Google Vision if no template
- Clients never see the word "template"

### **Admin System** (`/api/admin/*` + `/static/admin-*.html`)
- **Admin-only access**
- Template creation and editing
- Form scraper management
- Activity logging and audit trail
- Protected by RBAC (Role-Based Access Control)

---

## 🔧 **Step 1: Run the Migration**

First, add admin roles to your database:

```bash
# Apply the admin RBAC migration
psql $DATABASE_URL -f migrations/007_add_admin_roles.sql

# Or use Supabase MCP
# (if you have MCP configured)
```

This creates:
- `role` column in `users` table (`user`, `admin`, `superadmin`)
- `admin_activity` table for audit logging
- Helper functions: `is_admin()`, `log_admin_activity()`
- RLS policies for admin access

---

## 👤 **Step 2: Make Your User a Superadmin**

After you've created your user account (via signup), promote yourself to superadmin:

### **Option A: Via psql**

```sql
-- Replace with your actual email
UPDATE users 
SET role = 'superadmin' 
WHERE email = 'your-email@example.com';
```

### **Option B: Via Supabase Dashboard**

1. Go to Supabase Dashboard → Table Editor
2. Select `users` table
3. Find your user row
4. Change `role` from `user` to `superadmin`
5. Save

### **Option C: Via MCP (if configured)**

```bash
# Execute SQL via Supabase MCP
UPDATE users SET role = 'superadmin' WHERE email = 'your-email@example.com';
```

---

## 🔐 **Step 3: Log In**

```bash
# Start your server
uvicorn main:app --reload

# In browser, log in at:
http://localhost:8000/static/profile.html
```

Your auth token is automatically stored in `localStorage.auth_token`.

---

## 🎨 **Step 4: Access Admin Interface**

Once logged in as admin, you can access:

### **Admin Template Library**
```
http://localhost:8000/static/admin-templates.html
```

Features:
- View all templates
- See coverage stats
- Edit templates visually
- Monitor scraper status
- Admin-only access

### **Admin Template Editor**
```
http://localhost:8000/static/admin-template-editor-manual.html?form_id=w-4
```

Features:
- Visual PDF viewer
- Click-and-drag box drawing
- Search/create profile fields
- Field type selection
- Real-time coverage calculation
- Auto-backup on save

---

## 🚀 **Typical Admin Workflow**

### **Creating Templates**

1. **Auto-detect fields:**
   ```bash
   python3 create_template_auto.py downloaded_forms/form.pdf form-id
   ```
   - Uses Google Vision for 70-90% coverage
   - Creates initial template

2. **Refine manually:**
   - Open `http://localhost:8000/static/admin-templates.html`
   - Click "Edit" on the form
   - Fix/add/label fields
   - Save (creates automatic backup)

3. **Deploy:**
   - Template is now live for clients
   - Clients get 100% accurate filling
   - No manual work needed from them

### **Bulk Template Creation**

```bash
# Scrape and auto-create templates for all forms
python3 form_scraper.py scrape-all

# Review and refine each one
# Visit: http://localhost:8000/static/admin-templates.html
```

---

## 👥 **User Roles**

| Role | Access | Use Case |
|------|--------|----------|
| **user** | Client APIs only | Regular users filling forms |
| **admin** | Template management | Your team building templates |
| **superadmin** | Full system access | You (system owner) |

### **Adding More Admins**

```sql
-- Promote user to admin
UPDATE users 
SET role = 'admin' 
WHERE email = 'team-member@example.com';

-- Or create directly
INSERT INTO users (email, role) 
VALUES ('new-admin@example.com', 'admin');
```

---

## 📊 **Admin Activity Logging**

All admin actions are logged automatically:

```sql
-- View recent admin activity
SELECT * FROM admin_activity 
ORDER BY created_at DESC 
LIMIT 50;

-- View activity for specific template
SELECT * FROM admin_activity 
WHERE resource_type = 'template' 
AND resource_id = 'w-4';

-- View activity by admin
SELECT users.email, admin_activity.*
FROM admin_activity
JOIN users ON users.id = admin_activity.user_id
ORDER BY created_at DESC;
```

Logged actions include:
- `list_templates`
- `get_template`
- `save_template`
- `get_scraper_status`

---

## 🔒 **Security Features**

### **Authentication**
- JWT tokens via Supabase Auth
- Tokens stored in `localStorage`
- Automatic validation on every admin request

### **Authorization**
- RBAC at database level
- Role checked on every admin endpoint
- Non-admins get 403 Forbidden

### **Audit Trail**
- All admin actions logged
- IP address and user agent captured
- Full audit trail for compliance

### **RLS Policies**
- Row-level security on `admin_activity`
- Only admins can view activity logs
- Users can only see their own data

---

## 🎯 **Client Experience**

Clients have **zero knowledge** of templates:

```javascript
// Client uploads form
POST /api/process-form
{
  "pdf": "base64...",
  "profile_data": {...}
}

// System automatically:
// 1. Checks for template (internal)
// 2. Uses template if exists (100% accurate)
// 3. Falls back to Google Vision if not
// 4. Returns filled form

// Client just sees: "Form filled successfully!"
```

No "template" terminology. No admin access. Just seamless form filling.

---

## 🛠️ **Troubleshooting**

### **"Access denied: Admin privileges required"**
- Check your role: `SELECT role FROM users WHERE email = 'your-email@example.com'`
- Should be `admin` or `superadmin`
- Run migration if role column doesn't exist

### **"Authentication required"**
- Log in at `/static/profile.html`
- Check `localStorage.auth_token` in browser console
- Token should be present and valid

### **PDF won't load in editor**
- PDF must exist in `downloaded_forms/` directory
- Check template's `metadata.source_file` field
- Verify admin token is passed to `/api/admin/pdfs/` endpoint

### **Can't save template**
- Check you're logged in as admin
- Verify `templates/` directory exists and is writable
- Check browser console for errors

---

## 📝 **API Endpoints**

### **Admin Endpoints** (require admin role)

```
GET  /api/admin/templates              # List all templates
GET  /api/admin/templates/{form_id}    # Get template details
POST /api/admin/templates/{form_id}/save  # Save template
GET  /api/admin/scraper/status         # Get scraper status
GET  /api/admin/pdfs/{form_id}.pdf     # Serve PDF for editing
```

### **Public Endpoints** (no auth required)

```
POST /api/process-form                 # Fill form (clients)
GET  /api/profile-fields              # List available fields
POST /api/auth/signup                  # Create account
POST /api/auth/login                   # Login
```

---

## 🎉 **You're All Set!**

Your admin system is now:
- ✅ Secure (RBAC + JWT auth)
- ✅ Audited (all actions logged)
- ✅ Separate from client experience
- ✅ Ready for template management

**Admin URL:** `http://localhost:8000/static/admin-templates.html`

Let's build that template library! 🚀

