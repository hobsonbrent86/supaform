#!/usr/bin/env python3
"""
Automated testing script for i-130 form - V4 with multi-page support.
"""
import sys
import os
from pathlib import Path
from io import BytesIO
import fitz  # PyMuPDF
from PIL import Image
from advanced_form_detector import AdvancedFormDetector

# Simulate profile data for testing - expanded for i-130 form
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
    'emergency_contact_relationship': 'Spouse',
    'nationality': 'United States',
    'alien_number': 'A123456789',
    'graduation_year': '2007',
    'institution_name': 'State University',
    'highest_degree': 'Bachelor',
    'drivers_license': 'DL123456',
    'passport_number': 'P123456789',
}

def convert_pdf_pages_to_images(pdf_bytes, max_pages=None):
    """Convert PDF pages to PNG using PyMuPDF."""
    print("   Converting PDF pages to images (PyMuPDF)...")
    
    # Open PDF from bytes
    pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
    
    total_pages = len(pdf_document)
    if max_pages:
        total_pages = min(total_pages, max_pages)
    
    print(f"   Processing {total_pages} page(s)...")
    
    images = []
    for page_num in range(total_pages):
        page = pdf_document[page_num]
        
        # Render at 200 DPI (zoom = 200/72 = 2.78)
        mat = fitz.Matrix(2.78, 2.78)
        pix = page.get_pixmap(matrix=mat)
        
        # Convert to PNG bytes
        png_bytes = pix.pil_tobytes(format="PNG")
        images.append(png_bytes)
        print(f"      Page {page_num + 1}: {len(png_bytes)} bytes")
    
    pdf_document.close()
    
    return images

def test_i130_detection():
    """Test i-130 form field detection."""
    print("=" * 80)
    print("🧪 I-130 FORM DETECTION TEST V4 (Multi-Page)")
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
        print("📄 Detected PDF format, converting to images...")
        image_pages = convert_pdf_pages_to_images(file_content, max_pages=None)  # All pages
        print(f"✅ Converted {len(image_pages)} page(s)")
    else:
        image_pages = [file_content]
    
    # Initialize detector
    detector = AdvancedFormDetector(
        project_id="chatbot-443918",
        location="us"
    )
    
    # Detect fields from all pages
    all_fields = []
    for page_num, image_content in enumerate(image_pages, 1):
        print(f"\n{'='*80}")
        print(f"📄 PROCESSING PAGE {page_num}/{len(image_pages)}")
        print(f"{'='*80}")
        print(f"🔍 Running custom box detection with OCR labels...")
        
        fields = detector.detect_with_custom_box_detection(image_content, use_ocr_labels=True)
        print(f"   ✅ Detected {len(fields)} fields on page {page_num}")
        
        # Add page number to label for multi-page forms
        if len(image_pages) > 1:
            for field in fields:
                if field.label and not field.label.startswith('field_'):
                    field.label = f"P{page_num}_{field.label}"
        
        all_fields.extend(fields)
    
    print(f"\n{'='*80}")
    print(f"📊 COMBINED DETECTION RESULTS (ALL PAGES)")
    print(f"{'='*80}")
    print(f"   Total fields detected: {len(all_fields)}")
    
    # Show all labels
    print(f"\n🏷️  DETECTED FIELD LABELS (first 60):")
    labels_found = []
    for i, field in enumerate(all_fields[:60], 1):
        label = field.label if field.label else f"field_{i}"
        labels_found.append(label)
        clean_label = label.replace('P1_', '').replace('P2_', '')
        print(f"   {i:3d}. '{clean_label}' (page {1 if 'P1_' in label or not label.startswith('P') else 2})")
    
    if len(all_fields) > 60:
        print(f"   ... and {len(all_fields) - 60} more fields")
    
    # Test matching against profile
    print(f"\n🔗 TESTING PROFILE MATCHING (with smart inference):")
    from main import match_field_to_profile
    from smart_field_matcher import infer_unlabeled_field, get_field_context
    
    matched = 0
    unmatched = []
    matched_fields = []
    inferred_matches = 0
    
    for idx, field in enumerate(all_fields):
        label = field.label if field.label else "unlabeled"
        # Remove page prefix for matching
        clean_label = label.replace('P1_', '').replace('P2_', '').replace('P3_', '').replace('P4_', '')
        for i in range(5, 13):
            clean_label = clean_label.replace(f'P{i}_', '')
        
        # Try direct matching first
        value = match_field_to_profile(clean_label, MOCK_PROFILE)
        
        # If no match and it's an unlabeled field, try inference
        if not value and (clean_label.startswith('field_') or clean_label == 'unlabeled'):
            context = get_field_context(all_fields, idx, window=4)
            inferred_field = infer_unlabeled_field(clean_label, context, list(MOCK_PROFILE.keys()))
            if inferred_field and inferred_field in MOCK_PROFILE:
                value = MOCK_PROFILE[inferred_field]
                if value:
                    inferred_matches += 1
                    clean_label = f"{clean_label} (inferred: {inferred_field})"
        
        if value:
            matched += 1
            matched_fields.append((clean_label, value))
        else:
            unmatched.append(clean_label)
    
    print(f"\n✅ MATCHED FIELDS ({len(matched_fields)}):")
    for label, value in matched_fields[:30]:
        print(f"   ✅ '{label}' → {value[:30]}...")
    if len(matched_fields) > 30:
        print(f"   ... and {len(matched_fields) - 30} more")
    
    print(f"\n📈 MATCHING STATISTICS:")
    print(f"   Total fields: {len(all_fields)}")
    print(f"   Matched: {matched}")
    print(f"     - Direct matches: {matched - inferred_matches}")
    print(f"     - Inferred matches: {inferred_matches}")
    print(f"   Unmatched: {len(unmatched)}")
    if len(all_fields) > 0:
        coverage = (matched / len(all_fields)) * 100
        print(f"   Coverage: {coverage:.1f}%")
    else:
        coverage = 0
    
    if unmatched:
        print(f"\n❌ UNMATCHED FIELDS (first 40):")
        for label in unmatched[:40]:
            print(f"   - '{label}'")
        if len(unmatched) > 40:
            print(f"   ... and {len(unmatched) - 40} more")
    
    return {
        'total_fields': len(all_fields),
        'matched': matched,
        'coverage': coverage,
        'unmatched': unmatched,
        'fields': all_fields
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

