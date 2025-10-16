#!/usr/bin/env python3
"""
Script to create a Document AI Form Parser processor.
"""

from google.cloud import documentai_v1 as documentai

PROJECT_ID = "chatbot-443918"
LOCATION = "us"  # or "eu"
PROCESSOR_DISPLAY_NAME = "Form Filler Parser"

def create_processor(project_id: str, location: str, display_name: str):
    """Create a Form Parser processor."""
    try:
        client = documentai.DocumentProcessorServiceClient()
        parent = client.common_location_path(project_id, location)
        
        # Create processor request
        processor = documentai.Processor(
            display_name=display_name,
            type_="FORM_PARSER_PROCESSOR"
        )
        
        print(f"Creating Form Parser processor '{display_name}' in {location}...")
        
        response = client.create_processor(
            parent=parent,
            processor=processor
        )
        
        print(f"\n✅ Processor created successfully!")
        print(f"Name: {response.name}")
        print(f"Display Name: {response.display_name}")
        print(f"Type: {response.type_}")
        print(f"State: {response.state.name}")
        
        # Extract processor ID
        processor_id = response.name.split('/')[-1]
        print(f"\n📋 Configuration:")
        print(f"   GCP_PROJECT_ID={project_id}")
        print(f"   GCP_LOCATION={location}")
        print(f"   GCP_PROCESSOR_ID={processor_id}")
        
        print(f"\n🔗 View in console:")
        print(f"   https://console.cloud.google.com/ai/document-ai/processors/{processor_id}?project={project_id}")
        
        return response
        
    except Exception as e:
        print(f"❌ Error creating processor: {str(e)}")
        print("\nPossible issues:")
        print("1. Document AI API not enabled")
        print("2. Insufficient permissions")
        print("3. Processor type not available in this location")
        print("\nTry creating via the console instead:")
        print(f"https://console.cloud.google.com/ai/document-ai/processors?project={project_id}")
        return None

if __name__ == "__main__":
    print(f"🚀 Creating Document AI processor for project: {PROJECT_ID}\n")
    create_processor(PROJECT_ID, LOCATION, PROCESSOR_DISPLAY_NAME)


