#!/usr/bin/env python3
"""
Automated testing script for i-130 form - V2 with PDF support.
"""
import sys
import os
from pathlib import Path
from pdf2image import convert_from_bytes
from io import BytesIO
from PIL import Image
from advanced_form_detector import AdvancedFormDetector

# Simulate profile data for testing
MOCK_PROFILE = {
    'first_name': 'John',
    'middle_name': 'Robert',
    'last_name': 'Smith',
    'email': 'john.smith@email.com',
    'phone_mobile': '555-123-4567',
    'phone_home': '555-987-6543',
    'phone_work': '555-456-7890',
    'street_address_1': '123 Main Street',
    'street_address_2': 'Apt 4B',
    'city': 'New York',
    'state': 'NY',
    'zip_code': '10001',
    'country': 'United States',
    'date_of_birth': '01/15/1985',
    'ssn': '123-45-6789',
    'gender': 'Male',
    'marital_status': 'Married',
    'company_name': 'Tech Corp',
    'job_title': 'Software Engineer',
    'emergency_contact_name': 'Jane Smith',
    'emergency_contact_phone': '555-111-2222',
    'emergency_contact_relationship': 'Spouse'
}

def convert_pdf_to_image(pdf_bytes):
    """Convert PDF to first page image."""
    print("   Converting PDF to image...")
    images = convert_from_bytes(pdf_bytes, first_page=1, last_page=1, dpi=200)
    if not images:
        raise ValueError("No pages in PDF")
    
    # Convert to PNG bytes
    img = images[0]
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()

def test_i130_detection():
    """Test i-130 form field detection."""
    print("=" * 80)
    print("🧪 I-130 FORM DETECTION TEST V2")
    print("=" * 80)
    
    # Load the i-130 form
    form_path = Path("static/i-130 (1).png")
    if not form_path.exists():
        print(f"❌ Form not found: {form_path}")
        return None
    
    with open(form_path, 'rb') as f:
        file_content = f.read()
    
    print(f"✅ Loaded form: {len(file_content)} bytes")
    
    # Check if it's a PDF
    if file_content.startswith(b'%PDF'):
        print("📄 Detected PDF format, converting to image...")
        image_content = convert_pdf_to_image(file_content)
        print(f"✅ Converted to PNG: {len(image_content)} bytes")
    else:
        image_content = file_content
    
    # Initialize detector
    detector = AdvancedFormDetector(
        project_id="chatbot-443918",
        location="us"
    )
    
    # Detect fields using ONLY custom box detection (best for blank forms)
    print("\n🔍 Running custom box detection with label reading...")
    fields = detector.detect_with_custom_box_detection(image_content, use_ocr_labels=True)
    
    print(f"\n📊 DETECTION RESULTS:")
    print(f"   Total fields detected: {len(fields)}")
    
    # Show all labels
    print(f"\n🏷️  DETECTED FIELD LABELS:")
    labels_found = []
    for i, field in enumerate(fields, 1):
        label = field.label if field.label else f"field_{i}"
        labels_found.append(label)
        print(f"   {i:3d}. '{label}' (confidence: {field.confidence:.2f})")
    
    # Test matching against profile
    print(f"\n🔗 TESTING PROFILE MATCHING:")
    from main import match_field_to_profile
    
    matched = 0
    unmatched = []
    for field in fields:
        label = field.label if field.label else "unlabeled"
        value = match_field_to_profile(label, MOCK_PROFILE)
        if value:
            matched += 1
            print(f"   ✅ '{label}' → {value[:30]}...")
        else:
            unmatched.append(label)
    
    print(f"\n📈 MATCHING STATISTICS:")
    print(f"   Total fields: {len(fields)}")
    print(f"   Matched: {matched}")
    print(f"   Unmatched: {len(unmatched)}")
    if len(fields) > 0:
        coverage = (matched / len(fields)) * 100
        print(f"   Coverage: {coverage:.1f}%")
    else:
        coverage = 0
    
    if unmatched:
        print(f"\n❌ UNMATCHED FIELDS:")
        for label in unmatched[:20]:  # Show first 20
            print(f"   - '{label}'")
    
    return {
        'total_fields': len(fields),
        'matched': matched,
        'coverage': coverage,
        'unmatched': unmatched
    }

if __name__ == "__main__":
    result = test_i130_detection()
    if result:
        print(f"\n{'=' * 80}")
        print(f"✅ TEST COMPLETE")
        print(f"   Coverage: {result['coverage']:.1f}%")
        print(f"   Goal: 90%")
        if result['coverage'] < 90:
            print(f"   ⚠️  Need to improve by {90 - result['coverage']:.1f}%")
        else:
            print(f"   🎉 GOAL ACHIEVED!")
        print(f"{'=' * 80}")


