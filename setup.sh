#!/bin/bash

# Setup script for AI Form Filler with Google Cloud

echo "🚀 Setting up AI Form Filler..."
echo ""

# Set the project
echo "Setting Google Cloud project to chatbot-443918..."
gcloud config set project chatbot-443918

# Check if Document AI API is enabled
echo ""
echo "Checking if Document AI API is enabled..."
gcloud services list --enabled --filter="documentai.googleapis.com"

# Enable Document AI API if needed
echo ""
read -p "Do you want to enable Document AI API if it's not already enabled? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    gcloud services enable documentai.googleapis.com
    echo "✅ Document AI API enabled"
fi

# List available processors
echo ""
echo "Listing Document AI processors..."
gcloud alpha document-ai processors list --location=us 2>/dev/null || gcloud alpha document-ai processors list --location=us-central1 2>/dev/null || echo "No processors found or unable to list. You may need to create one in the console."

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "Creating .env file..."
    cp .env.example .env
    echo "✅ Created .env file. Please update it with your processor ID and credentials path."
fi

echo ""
echo "📝 Next steps:"
echo "1. If you need to authenticate, run: gcloud auth login"
echo "2. If you need to set application default credentials, run: gcloud auth application-default login"
echo "3. Update the .env file with your Document AI processor ID"
echo "4. Create a service account and download the JSON key if needed"
echo "5. Install Python dependencies: pip install -r requirements.txt"
echo "6. Run the application: python main.py"
echo ""
echo "For more information, see README.md"


