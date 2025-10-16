#!/usr/bin/env python3
"""
Test for 100% form fill coverage.
Uses comprehensive profile data and intelligent field matching.
"""

import asyncio
import sys
import logging
from pathlib import Path
from smart_box_detector import SmartBoxDetector
from acroform_field_parser import acroform_parser

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# COMPREHENSIVE profile data - covering all common i-130 fields
COMPREHENSIVE_PROFILE = {
    # Petitioner (you) - Basic Info
    'applicant.first_name': 'John',
    'applicant.middle_name': 'Robert',
    'applicant.last_name': 'Smith',
    'applicant.maiden_name': '',  # Not applicable
    'applicant.email': 'john.smith@email.com',
    'applicant.phone_mobile': '555-123-4567',
    'applicant.phone_work': '555-987-6543',
    'applicant.phone_home': '555-111-2222',
    
    # Petitioner Address
    'applicant.street_address_1': '123 Main Street',
    'applicant.street_address_2': 'Apt 4B',
    'applicant.city': 'New York',
    'applicant.state': 'NY',
    'applicant.zip_code': '10001',
    'applicant.country': 'United States',
    
    # Petitioner Personal
    'applicant.date_of_birth': '01/15/1985',
    'applicant.ssn': '123-45-6789',
    'applicant.gender': 'Male',
    'applicant.marital_status': 'Married',
    'applicant.nationality': 'United States',
    'applicant.country_of_birth': 'United States',
    'applicant.city_of_birth': 'Boston',
    
    # Petitioner Immigration
    'applicant.alien_number': 'A123456789',
    'applicant.passport_number': 'P123456789',
    'applicant.visa_number': '',
    'applicant.port_of_entry': 'JFK Airport',
    
    # Petitioner Employment
    'applicant.company_name': 'Tech Corp',
    'applicant.job_title': 'Software Engineer',
    'applicant.occupation': 'Software Engineer',
    
    # Beneficiary (relative) - Basic Info
    'beneficiary.first_name': 'Maria',
    'beneficiary.middle_name': 'Elena',
    'beneficiary.last_name': 'Garcia',
    'beneficiary.maiden_name': 'Rodriguez',
    'beneficiary.email': 'maria.garcia@email.com',
    'beneficiary.phone_mobile': '555-222-3333',
    
    # Beneficiary Address
    'beneficiary.street_address_1': '456 Oak Avenue',
    'beneficiary.street_address_2': '',
    'beneficiary.city': 'Mexico City',
    'beneficiary.state': 'CDMX',
    'beneficiary.zip_code': '01234',
    'beneficiary.country': 'Mexico',
    
    # Beneficiary Personal
    'beneficiary.date_of_birth': '03/22/1987',
    'beneficiary.ssn': '',  # Not applicable for foreign national
    'beneficiary.gender': 'Female',
    'beneficiary.marital_status': 'Married',
    'beneficiary.nationality': 'Mexico',
    'beneficiary.country_of_birth': 'Mexico',
    'beneficiary.city_of_birth': 'Guadalajara',
    
    # Beneficiary Immigration
    'beneficiary.alien_number': 'A987654321',
    'beneficiary.passport_number': 'M987654321',
    'beneficiary.visa_number': 'V123456',
    
    # Relationship
    'relationship.type': 'spouse',
    'relationship.date_of_marriage': '06/15/2020',
    'relationship.place_of_marriage': 'Los Angeles, CA',
    'relationship.in_wedlock': 'Yes',
    'relationship.date_marriage_ended': '',
    'relationship.spouse': 'Yes',
    'relationship.parent': 'No',
    'relationship.child': 'No',
    'relationship.sibling': 'No',
    
    # Physical attributes
    'applicant.eye_color': 'Brown',
    'applicant.hair_color': 'Black',
    'applicant.height_feet': '5',
    'applicant.height_inches': '10',
    'applicant.weight': '170',
    'applicant.ethnicity': 'White',
    
    # Additional dates
    'applicant.date_of_arrival': '01/10/2020',
    'applicant.date_of_admission': '01/10/2020',
    'applicant.date_of_issuance': '12/01/2019',
    'applicant.expiration_date': '12/01/2029',
    'applicant.employment_start_date': '03/15/2020',
    'applicant.date_from': '01/01/2020',
    'applicant.date_to': '12/31/2020',
    'applicant.date_filed': '10/16/2025',
    'applicant.date_of_signature': '10/16/2025',
    
    # Immigration details
    'applicant.class_of_admission': 'B-2',
    'applicant.i94_number': '1234567890123',
    'applicant.port_of_entry': 'JFK Airport, New York',
    'applicant.manner_of_entry': 'Visitor',
    'applicant.status_expiration': '07/10/2020',
    
    # Additional info
    'applicant.additional_info': '',
    
    # Form metadata
    'form.page_number': '1',
    'form.part_number': '1',
    'form.checkbox_yes': 'X',
    'form.checkbox_no': '',
    'form.checkbox': 'X',
    'form.item_number': '1',
    'form.signature': '',  # Signatures aren't auto-filled
    
    # Interpreter/Preparer
    'interpreter.organization': 'Translation Services Inc',
    'preparer.business_name': 'Law Firm LLC',
    
    # Representative
    'representative.name': 'John Attorney',
    
    # Language
    'applicant.language': 'English',
    
    # Additional marital
    'applicant.number_of_marriages': '1',
    
    # Immigration history (usually No)
    'applicant.exclusion_history': 'No',
    'applicant.removal_history': 'No',
    'applicant.rescission_history': 'No',
    'applicant.result': '',
    
    # Citizenship status
    'applicant.us_citizen': 'Yes',
    'applicant.lpr_status': 'No',
    
    # Additional relationship
    'relationship.out_of_wedlock': 'No',
    
    # Place of issuance
    'applicant.place_of_issuance': 'New York',
    
    # Unit type
    'applicant.unit_type': 'Apt',
    
    # Emergency contact
    'emergency_contact_name': 'Jane Smith',
    'emergency_contact_phone': '555-444-5555',
    'emergency_contact_relationship': 'Mother',
}

async def test_100_percent_coverage():
    """Test with comprehensive profile to see how close we get to 100%."""
    print("=" * 80)
    print("🎯 100% COVERAGE TEST")
    print("=" * 80)
    print()
    
    # Load form
    form_path = Path("static/i-130 (1).png")
    if not form_path.exists():
        print(f"❌ Form not found: {form_path}")
        return False
    
    with open(form_path, 'rb') as f:
        content = f.read()
    
    print(f"✅ Loaded form: {len(content)} bytes")
    is_pdf = content.startswith(b'%PDF')
    print(f"   Format: {'PDF' if is_pdf else 'IMAGE'}")
    
    if not is_pdf:
        print("   Converting to PDF...")
        from PIL import Image
        import io
        img = Image.open(io.BytesIO(content))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        buffer = io.BytesIO()
        img.save(buffer, format='PDF')
        content = buffer.getvalue()
    
    print()
    
    # Detect fields
    print("🔍 DETECTING FIELDS")
    print("-" * 80)
    detector = SmartBoxDetector()
    boxes = detector.detect_from_pdf(content)
    
    print(f"   Total fields detected: {len(boxes)}")
    print()
    
    if not boxes:
        print("❌ No fields detected!")
        return False
    
    # Analyze field names
    print("📊 ANALYZING FIELD NAMES")
    print("-" * 80)
    field_names = [box.label for box in boxes if box.label]
    
    # Parse all fields to see what we can map
    print(f"   Parsing {len(field_names)} field names...")
    mapping = acroform_parser.parse_all_fields(field_names)
    
    print(f"   ✅ Can map: {len(mapping)} fields ({len(mapping)/len(field_names)*100:.1f}%)")
    print()
    
    # Analyze unmapped fields
    unmapped_fields = [name for name in field_names if name not in mapping]
    if unmapped_fields:
        print(f"⚠️  UNMAPPED FIELDS ({len(unmapped_fields)}):")
        
        # Extract unique semantic names
        unmapped_semantics = set()
        for name in unmapped_fields:
            semantic = acroform_parser.extract_semantic_name(name)
            unmapped_semantics.add(semantic)
        
        print(f"   Unique semantic names: {len(unmapped_semantics)}")
        for i, semantic in enumerate(sorted(unmapped_semantics)[:30], 1):
            print(f"   {i:3d}. {semantic}")
        
        if len(unmapped_semantics) > 30:
            print(f"   ... and {len(unmapped_semantics) - 30} more")
        print()
    
    # Test filling with profile data
    print("🎨 SIMULATING FILL WITH PROFILE DATA")
    print("-" * 80)
    
    fillable = 0
    filled = 0
    by_category = {}
    
    for box in boxes:
        if not box.label:
            continue
        
        fillable += 1
        
        # Try to get fill value
        fill_value = acroform_parser.get_fill_value(box.label, COMPREHENSIVE_PROFILE)
        
        if fill_value:
            filled += 1
            
            # Track by field category
            profile_field = acroform_parser.match_to_profile(box.label)
            if profile_field:
                category = profile_field.split('.')[0]
                by_category[category] = by_category.get(category, 0) + 1
    
    print(f"   Fillable fields: {fillable}")
    print(f"   Successfully filled: {filled}")
    print(f"   Fill rate: {filled/fillable*100:.1f}%")
    print()
    
    if by_category:
        print("   Filled by category:")
        for category, count in sorted(by_category.items()):
            print(f"   - {category}: {count} fields")
        print()
    
    # Summary
    print("=" * 80)
    print("📈 FINAL RESULTS")
    print("=" * 80)
    print(f"   Total fields in form: {len(boxes)}")
    print(f"   Fields with labels: {len(field_names)} ({len(field_names)/len(boxes)*100:.1f}%)")
    print(f"   Fields we can map: {len(mapping)} ({len(mapping)/len(field_names)*100:.1f}%)")
    print(f"   Fields we can fill: {filled} ({filled/fillable*100:.1f}%)")
    print()
    
    # Calculate overall coverage
    overall_coverage = (filled / len(boxes)) * 100
    print(f"   🎯 OVERALL COVERAGE: {overall_coverage:.1f}%")
    print()
    
    if overall_coverage >= 100:
        print("   🎉 100% COVERAGE ACHIEVED!")
        return True
    elif overall_coverage >= 90:
        print(f"   ✅ EXCELLENT: {overall_coverage:.1f}% coverage")
        print(f"   Need {100 - overall_coverage:.1f}% more for 100%")
        return True
    elif overall_coverage >= 75:
        print(f"   ✅ GOOD: {overall_coverage:.1f}% coverage")
        print(f"   Need {100 - overall_coverage:.1f}% more for 100%")
        return True
    else:
        print(f"   ⚠️  NEEDS WORK: {overall_coverage:.1f}% coverage")
        print(f"   Need {100 - overall_coverage:.1f}% more for 100%")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_100_percent_coverage())
    sys.exit(0 if result else 1)

