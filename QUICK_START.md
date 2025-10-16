# Quick Start Guide

## 🎉 Your AI Form Filler is Ready!

Your application is currently **running** at:
**http://localhost:8000**

## ✅ What's Configured

- **Project ID**: chatbot-443918
- **Processor**: Form Filler Parser (7329cb40b87389cd)
- **Location**: us
- **Status**: ✅ Running

## 🚀 How to Use

### Step 1: Open the Application
Open your browser and go to:
```
http://localhost:8000
```

### Step 2: Upload a Form
1. Click "Choose Form Image"
2. Select any form image (PNG, JPG, etc.)
3. Click "Fill Form"

### Step 3: View the Result
The AI will:
1. Parse your form using Google Document AI
2. Identify form fields (first name, last name, address, date)
3. Fill them with the dummy data
4. Display the completed form

## 📋 Current Dummy Data

The application fills forms with this data:
```json
{
    "first name": "John",
    "last name": "Doe",
    "address": "123 Main St, Anytown, USA",
    "date": "2025-10-13"
}
```

## 🧪 Testing with Sample Forms

To test the application, you need form images with labeled fields. Here are some options:

### Option 1: Create a Simple Test Form
Use any image editor or even a PDF converted to image with fields like:
- First Name: ___________
- Last Name: ___________
- Address: ___________
- Date: ___________

### Option 2: Use Online Form Templates
- Download a form template from the web
- Convert it to PNG/JPG
- Upload it to the application

### Option 3: Use Google Docs/Word
1. Create a document with form fields
2. Take a screenshot or export as image
3. Upload to the application

## 🎨 Customizing the Data

To change what data gets filled into forms, edit `main.py`:

```python
DUMMY_DATA = {
    "first name": "Your Name",
    "last name": "Your Last Name",
    "address": "Your Address",
    "date": "2025-10-14"
}
```

You can add more fields as needed!

## 🛠️ Management Commands

### Stop the Server
```bash
# Find the process
ps aux | grep "python3 main.py"

# Kill it
kill <PID>
```

Or use Ctrl+C if running in foreground.

### Restart the Server
```bash
python3 main.py
```

### View Logs
If running in background, check stdout/stderr

### List All Processors
```bash
python3 list_processors.py
```

### Create Another Processor
```bash
python3 create_processor.py
```

## 🔍 API Documentation

Once running, visit:
- **Interactive API Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

## 📱 Testing the API Directly

### Using curl:
```bash
curl -X POST "http://localhost:8000/api/fill-form" \
  -F "file=@/path/to/your/form.png" \
  --output filled_form.png
```

### Using Python:
```python
import requests

with open('form.png', 'rb') as f:
    files = {'file': f}
    response = requests.post(
        'http://localhost:8000/api/fill-form',
        files=files
    )
    
with open('filled_form.png', 'wb') as f:
    f.write(response.content)
```

## 🐛 Troubleshooting

### Port Already in Use
If port 8000 is busy:
```bash
# Find what's using port 8000
lsof -i :8000

# Kill it
kill -9 <PID>
```

Or change the port in `main.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8080)
```

### Authentication Errors
Make sure you're authenticated:
```bash
gcloud auth application-default login
```

### No Text Appearing on Forms
The Document AI parser needs to recognize field labels that match your `DUMMY_DATA` keys. The matching is case-insensitive but must be exact. If fields aren't being filled:

1. Check what fields Document AI detected
2. Update `DUMMY_DATA` to match those field names
3. Or update your form to use standard field names

## 📚 Next Steps

1. **Test with real forms** - Upload various form types to see how well it works
2. **Customize the data** - Update `DUMMY_DATA` with your actual data
3. **Improve text placement** - Adjust font size and positioning in `main.py`
4. **Add more fields** - Extend `DUMMY_DATA` with additional form fields
5. **Deploy to production** - Consider deploying to Cloud Run or App Engine

## 🎯 View Your Processor

Check out your Form Parser processor in the Google Cloud Console:
https://console.cloud.google.com/ai/document-ai/processors/7329cb40b87389cd?project=chatbot-443918

## 📖 More Information

- See `README.md` for detailed setup information
- See `GOOGLE_CLOUD_SETUP.md` for Google Cloud configuration options
- Visit https://cloud.google.com/document-ai for Document AI documentation

---

**Need help?** Check the console output for error messages or visit the Google Cloud Console to view your processor's usage and performance.


