# Google Cloud Setup Guide

## Current Configuration

- **Authenticated Account**: brent@wytebox.ai
- **Current Project**: wytebox-vertex  
- **Target Project**: chatbot-443918

## Quick Setup Options

### Option 1: Use Application Default Credentials (Recommended for Local Development)

This approach uses your user credentials without requiring password re-entry:

```bash
# Authenticate with application default credentials
gcloud auth application-default login --project=chatbot-443918

# This will open a browser for authentication
# After completing, the credentials will be saved locally
```

### Option 2: Use Service Account

If you prefer to use a service account:

```bash
# Create a service account
gcloud iam service-accounts create form-filler-sa \
  --display-name="Form Filler Service Account" \
  --project=chatbot-443918

# Grant Document AI permissions
gcloud projects add-iam-policy-binding chatbot-443918 \
  --member="serviceAccount:form-filler-sa@chatbot-443918.iam.gserviceaccount.com" \
  --role="roles/documentai.apiUser"

# Create and download key
gcloud iam service-accounts keys create ~/form-filler-key.json \
  --iam-account=form-filler-sa@chatbot-443918.iam.gserviceaccount.com \
  --project=chatbot-443918

# Set the environment variable
export GOOGLE_APPLICATION_CREDENTIALS="$HOME/form-filler-key.json"
```

### Option 3: Switch Project Temporarily

```bash
# Switch to the chatbot project
gcloud config set project chatbot-443918

# When done, switch back
gcloud config set project wytebox-vertex
```

## Enable Document AI API

```bash
# Enable the API for the chatbot project
gcloud services enable documentai.googleapis.com --project=chatbot-443918
```

## Create a Document AI Form Parser Processor

### Via Console (Easiest)
1. Go to https://console.cloud.google.com/ai/document-ai/processors
2. Select project `chatbot-443918`
3. Click "Create Processor"
4. Select "Form Parser"
5. Choose a location (e.g., `us` or `us-central1`)
6. Copy the Processor ID

### Via gcloud CLI

```bash
# List available processor types
gcloud alpha document-ai processor-types list \
  --location=us \
  --project=chatbot-443918

# Create a Form Parser processor
gcloud alpha document-ai processors create \
  --display-name="Form Filler Parser" \
  --type=FORM_PARSER_PROCESSOR \
  --location=us \
  --project=chatbot-443918
```

## List Existing Processors

```bash
# List processors in the US region
gcloud alpha document-ai processors list \
  --location=us \
  --project=chatbot-443918

# Or try us-central1
gcloud alpha document-ai processors list \
  --location=us-central1 \
  --project=chatbot-443918
```

## Update Application Configuration

Once you have your processor ID, update the application:

### Method 1: Environment Variables

```bash
export GCP_PROJECT_ID="chatbot-443918"
export GCP_LOCATION="us"  # or "us-central1"
export GCP_PROCESSOR_ID="your-processor-id-here"
export GOOGLE_APPLICATION_CREDENTIALS="path/to/credentials.json"
```

### Method 2: Create a .env file

Create a `.env` file in the project root:

```env
GCP_PROJECT_ID=chatbot-443918
GCP_LOCATION=us
GCP_PROCESSOR_ID=your-processor-id
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

Then install python-dotenv:
```bash
pip install python-dotenv
```

And add to main.py:
```python
from dotenv import load_dotenv
load_dotenv()
```

## Test the Configuration

```bash
# Test Document AI access
gcloud alpha document-ai processors list \
  --location=us \
  --project=chatbot-443918

# Run the application
python main.py
```

## Troubleshooting

### "Reauthentication required"
Run: `gcloud auth application-default login`

### "Permission denied"
Make sure your account has the `roles/documentai.apiUser` role:
```bash
gcloud projects add-iam-policy-binding chatbot-443918 \
  --member="user:brent@wytebox.ai" \
  --role="roles/documentai.apiUser"
```

### "API not enabled"
Enable the API:
```bash
gcloud services enable documentai.googleapis.com --project=chatbot-443918
```

### Check current configuration
```bash
gcloud config list
gcloud auth list
```

## Security Best Practices

1. **Never commit credentials** to version control
2. Add these to `.gitignore`:
   ```
   *.json
   .env
   *-key.json
   service-account*.json
   ```
3. Use service accounts for production
4. Use Application Default Credentials for local development
5. Rotate keys regularly
6. Use least-privilege IAM roles


