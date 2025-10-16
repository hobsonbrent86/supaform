#!/usr/bin/env python3
"""
Test the new SMART box detection system.
This should detect ACTUAL fillable areas, not labels.
"""

import sys
import asyncio
from pathlib import Path
from smart_box_detector import SmartBoxDetector

# Mock profile for testing
MOCK_PROFILE = {
    'applicant.first_name': 'John',
    'applicant.middle_name': 'Robert',
    'applicant.last_name': 'Smith',
    'applicant.email': 'john.smith@email.com',
    'applicant.phone_mobile': '555-123-4567',
    'applicant.street_address_1': '123 Main Street',
    'applicant.street_address_2': 'Apt 4B',
    'applicant.city': 'New York',
    'applicant.state': 'NY',
    'applicant.zip_code': '10001',
    'applicant.country': 'United States',
    'applicant.date_of_birth': '01/15/1985',
}

async def test_detection():
    """Test smart box detection on i-130 form."""
    print("=" * 80)
    print("🎯 SMART BOX DETECTION TEST")
    print("=" * 80)
    
    # Load form
    form_path = Path("static/i-130 (1).png")
    if not form_path.exists():
        print(f"❌ Form not found: {form_path}")
        return
    
    with open(form_path, 'rb') as f:
        content = f.read()
    
    print(f"✅ Loaded form: {len(content)} bytes")
    
    # Check if it's a PDF or image
    is_pdf = content.startswith(b'%PDF')
    print(f"   Format: {'PDF' if is_pdf else 'IMAGE'}")
    
    # If image, convert to PDF
    if not is_pdf:
        print("   Converting image to PDF...")
        from PIL import Image
        import io
        img = Image.open(io.BytesIO(content))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        buffer = io.BytesIO()
        img.save(buffer, format='PDF')
        content = buffer.getvalue()
        print(f"   ✅ Converted to PDF: {len(content)} bytes")
    
    # Detect boxes
    detector = SmartBoxDetector()
    boxes = detector.detect_from_pdf(content)
    
    print(f"\n📊 DETECTION RESULTS")
    print(f"   Total boxes found: {len(boxes)}")
    
    if not boxes:
        print("\n❌ NO BOXES DETECTED!")
        print("   This means either:")
        print("   1. The PDF has no AcroForm fields")
        print("   2. Visual detection failed to find boxes")
        print("   3. The form is too complex/noisy")
        return
    
    # Show first 20 boxes
    print(f"\n🏷️  DETECTED BOXES (first 20):")
    for i, box in enumerate(boxes[:20], 1):
        label = box.label if box.label else "(unlabeled)"
        print(f"   {i:3d}. '{label}' @ ({box.x:.3f}, {box.y:.3f}) [{box.width:.3f}x{box.height:.3f}]")
        print(f"        Type: {box.field_type}, Page: {box.page_num + 1}, Confidence: {box.confidence:.2f}")
    
    if len(boxes) > 20:
        print(f"   ... and {len(boxes) - 20} more")
    
    # Count by type
    text_boxes = sum(1 for b in boxes if b.field_type == 'text')
    checkboxes = sum(1 for b in boxes if b.field_type == 'checkbox')
    print(f"\n📈 BOX TYPES:")
    print(f"   Text fields: {text_boxes}")
    print(f"   Checkboxes: {checkboxes}")
    
    # Count labeled vs unlabeled
    labeled = sum(1 for b in boxes if b.label)
    print(f"\n🏷️  LABELS:")
    print(f"   Labeled: {labeled} ({labeled/len(boxes)*100:.1f}%)")
    print(f"   Unlabeled: {len(boxes) - labeled} ({(len(boxes)-labeled)/len(boxes)*100:.1f}%)")
    
    # Show coverage by page
    from collections import Counter
    pages = Counter(b.page_num for b in boxes)
    print(f"\n📄 PAGES:")
    for page_num in sorted(pages.keys()):
        print(f"   Page {page_num + 1}: {pages[page_num]} boxes")
    
    print(f"\n{'=' * 80}")
    print("✅ TEST COMPLETE")
    print(f"{'=' * 80}")

if __name__ == "__main__":
    asyncio.run(test_detection())

