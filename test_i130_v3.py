#!/usr/bin/env python3
"""
Automated testing script for i-130 form - V3 with PyMuPDF.
"""
import sys
import os
from pathlib import Path
from io import BytesIO
import fitz  # PyMuPDF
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
    """Convert PDF first page to PNG using PyMuPDF."""
    print("   Converting PDF to image (PyMuPDF)...")
    
    # Open PDF from bytes
    pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
    
    # Get first page
    page = pdf_document[0]
    
    # Render at 200 DPI (zoom = 200/72 = 2.78)
    mat = fitz.Matrix(2.78, 2.78)
    pix = page.get_pixmap(matrix=mat)
    
    # Convert to PNG bytes
    png_bytes = pix.pil_tobytes(format="PNG")
    
    pdf_document.close()
    
    return png_bytes

def test_i130_detection():
    """Test i-130 form field detection."""
    print("=" * 80)
    print("🧪 I-130 FORM DETECTION TEST V3")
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
    print("\n🔍 Running custom box detection with OCR label reading...")
    fields = detector.detect_with_custom_box_detection(image_content, use_ocr_labels=True)
    
    print(f"\n📊 DETECTION RESULTS:")
    print(f"   Total fields detected: {len(fields)}")
    
    # Show all labels
    print(f"\n🏷️  DETECTED FIELD LABELS (first 50):")
    labels_found = []
    for i, field in enumerate(fields[:50], 1):
        label = field.label if field.label else f"field_{i}"
        labels_found.append(label)
        print(f"   {i:3d}. '{label}' (confidence: {field.confidence:.2f})")
    
    if len(fields) > 50:
        print(f"   ... and {len(fields) - 50} more fields")
    
    # Test matching against profile
    print(f"\n🔗 TESTING PROFILE MATCHING:")
    from main import match_field_to_profile
    
    matched = 0
    unmatched = []
    matched_fields = []
    for field in fields:
        label = field.label if field.label else "unlabeled"
        value = match_field_to_profile(label, MOCK_PROFILE)
        if value:
            matched += 1
            matched_fields.append((label, value))
        else:
            unmatched.append(label)
    
    print(f"\n✅ MATCHED FIELDS ({len(matched_fields)}):")
    for label, value in matched_fields[:20]:
        print(f"   ✅ '{label}' → {value[:30]}...")
    if len(matched_fields) > 20:
        print(f"   ... and {len(matched_fields) - 20} more")
    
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
        print(f"\n❌ UNMATCHED FIELDS (first 30):")
        for label in unmatched[:30]:
            print(f"   - '{label}'")
        if len(unmatched) > 30:
            print(f"   ... and {len(unmatched) - 30} more")
    
    return {
        'total_fields': len(fields),
        'matched': matched,
        'coverage': coverage,
        'unmatched': unmatched,
        'fields': fields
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
        
        sys.exit(0 if result['coverage'] >= 90 else 1)


