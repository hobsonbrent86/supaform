#!/usr/bin/env python3
"""
Script to create a Document AI Layout Parser processor.
"""

from google.cloud import documentai_v1 as documentai

PROJECT_ID = "chatbot-443918"
LOCATION = "us"
PROCESSOR_DISPLAY_NAME = "Form Layout Detector"

def create_layout_processor(project_id: str, location: str, display_name: str):
    """Create a Layout Parser processor."""
    try:
        client = documentai.DocumentProcessorServiceClient()
        parent = client.common_location_path(project_id, location)
        
        # Create processor request for LAYOUT_PARSER
        processor = documentai.Processor(
            display_name=display_name,
            type_="LAYOUT_PARSER_PROCESSOR"
        )
        
        print(f"Creating Layout Parser processor '{display_name}' in {location}...")
        
        response = client.create_processor(
            parent=parent,
            processor=processor
        )
        
        print(f"\n✅ Layout Parser created successfully!")
        print(f"Name: {response.name}")
        print(f"Display Name: {response.display_name}")
        print(f"Type: {response.type_}")
        print(f"State: {response.state.name}")
        
        # Extract processor ID
        processor_id = response.name.split('/')[-1]
        print(f"\n📋 Configuration:")
        print(f"   LAYOUT_PROCESSOR_ID={processor_id}")
        
        return response
        
    except Exception as e:
        print(f"❌ Error creating layout processor: {str(e)}")
        return None

if __name__ == "__main__":
    print(f"🚀 Creating Layout Parser for project: {PROJECT_ID}\n")
    create_layout_processor(PROJECT_ID, LOCATION, PROCESSOR_DISPLAY_NAME)


