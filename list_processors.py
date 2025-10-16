#!/usr/bin/env python3
"""
Script to list Document AI processors in your Google Cloud project.
"""

from google.cloud import documentai_v1 as documentai
import os

PROJECT_ID = "chatbot-443918"
LOCATIONS = ["us", "eu"]  # Common locations

def list_processors(project_id: str, location: str):
    """List all processors in a given location."""
    try:
        client = documentai.DocumentProcessorServiceClient()
        parent = client.common_location_path(project_id, location)
        
        print(f"\n📍 Checking location: {location}")
        print("=" * 60)
        
        processors = client.list_processors(parent=parent)
        processor_list = list(processors)
        
        if not processor_list:
            print(f"No processors found in {location}")
            return None
        
        print(f"Found {len(processor_list)} processor(s):\n")
        
        for processor in processor_list:
            print(f"Name: {processor.name}")
            print(f"Display Name: {processor.display_name}")
            print(f"Type: {processor.type_}")
            print(f"State: {processor.state.name}")
            
            # Extract processor ID from the name
            processor_id = processor.name.split('/')[-1]
            print(f"Processor ID: {processor_id}")
            print("-" * 60)
            
        return processor_list
        
    except Exception as e:
        print(f"Error listing processors in {location}: {str(e)}")
        return None

def main():
    print(f"🔍 Listing Document AI processors for project: {PROJECT_ID}")
    
    all_processors = []
    for location in LOCATIONS:
        processors = list_processors(PROJECT_ID, location)
        if processors:
            all_processors.extend(processors)
    
    if all_processors:
        print("\n✅ Found processors! Update your .env or environment variables:")
        print(f"   GCP_PROJECT_ID={PROJECT_ID}")
        first_processor = all_processors[0]
        processor_id = first_processor.name.split('/')[-1]
        location = first_processor.name.split('/')[3]
        print(f"   GCP_LOCATION={location}")
        print(f"   GCP_PROCESSOR_ID={processor_id}")
    else:
        print("\n⚠️  No processors found. You need to create one!")
        print("\nOptions:")
        print("1. Use the Google Cloud Console (easiest):")
        print(f"   https://console.cloud.google.com/ai/document-ai/processors?project={PROJECT_ID}")
        print("   - Click 'Create Processor'")
        print("   - Select 'Form Parser'")
        print("   - Choose a location (us or eu)")
        print("   - Copy the Processor ID")
        print("\n2. Use the REST API")
        print("3. Use the Python client library (see create_processor.py)")

if __name__ == "__main__":
    main()


