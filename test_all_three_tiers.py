#!/usr/bin/env python3
"""
Test All Three Tiers
Demonstrates the complete tiered system in action.
"""

import sys
from pathlib import Path

# Test PDF
TEST_PDF = "static/i-130 (1).png"  # We'll convert this

MOCK_PROFILE = {
    # Basic Info
    "applicant.first_name": "John",
    "applicant.middle_name": "Michael",
    "applicant.last_name": "Smith",
    "applicant.date_of_birth": "01/15/1985",
    "applicant.ssn": "123-45-6789",
    
    # Address
    "applicant.street_number": "123",
    "applicant.street_name": "Main Street",
    "applicant.city": "New York",
    "applicant.state": "NY",
    "applicant.zip_code": "10001",
    "applicant.country": "United States",
    
    # Contact
    "applicant.phone": "(555) 123-4567",
    "applicant.email": "john.smith@example.com",
    
    # Beneficiary
    "beneficiary.first_name": "Jane",
    "beneficiary.middle_name": "Marie",
    "beneficiary.last_name": "Smith",
    "beneficiary.date_of_birth": "03/20/1988",
    
    # Relationship
    "relationship.type": "Spouse",
    "applicant.marital_status": "Married",
}

def test_tier(tier_name: str, pdf_path: str):
    """Test a specific tier."""
    print(f"\n{'=' * 70}")
    print(f"🎯 TESTING TIER: {tier_name.upper()}")
    print("=" * 70)
    
    from tiered_filling_system import tiered_system
    
    # Read PDF
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        print(f"❌ File not found: {pdf_path}")
        return None
    
    with open(pdf_path, 'rb') as f:
        pdf_bytes = f.read()
    
    # Test filling
    result = tiered_system.fill_form_tiered(
        pdf_bytes=pdf_bytes,
        profile_data=MOCK_PROFILE,
        tier=tier_name,
        user_id="test_user_123"
    )
    
    # Display results
    print(f"\n📊 RESULTS:")
    print(f"   Tier used: {result.tier_used.value}")
    print(f"   Coverage: {result.coverage:.1f}%")
    print(f"   Fields filled: {result.filled_fields}/{result.total_fields}")
    print(f"   Cost: ${result.cost_estimate:.4f}")
    
    if result.upgrade_available:
        print(f"\n💡 UPGRADE AVAILABLE:")
        print(f"   {result.upgrade_message}")
    
    print(f"\n📋 Metadata:")
    for key, value in result.metadata.items():
        print(f"   {key}: {value}")
    
    # Show sample mappings
    if result.fill_mappings:
        print(f"\n📝 Sample Mappings (first 10):")
        for idx, (field_name, fill_value) in enumerate(list(result.fill_mappings.items())[:10]):
            print(f"   {idx + 1}. {field_name[:50]}...")
            print(f"      → {fill_value}")
    
    return result

def test_auto_tier(pdf_path: str):
    """Test auto tier (tries best available)."""
    print(f"\n{'=' * 70}")
    print(f"🎯 TESTING TIER: AUTO (BEST AVAILABLE)")
    print("=" * 70)
    
    from tiered_filling_system import tiered_system
    
    # Read PDF
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        print(f"❌ File not found: {pdf_path}")
        return None
    
    with open(pdf_path, 'rb') as f:
        pdf_bytes = f.read()
    
    # Show what's available
    print(f"\n🔍 Detecting available options...")
    from template_manager import template_manager
    form_id = template_manager.detect_form_type(pdf_bytes)
    has_template = template_manager.has_template(form_id) if form_id else False
    
    from vision_field_analyzer import vision_analyzer
    has_vision = vision_analyzer.is_available()
    
    print(f"   Form type: {form_id or 'unknown'}")
    print(f"   Template available: {'✅ YES' if has_template else '❌ NO'}")
    print(f"   Vision available: {'✅ YES' if has_vision else '❌ NO'}")
    
    # Test auto
    result = tiered_system.fill_form_tiered(
        pdf_bytes=pdf_bytes,
        profile_data=MOCK_PROFILE,
        tier="auto",
        user_id="test_user_123"
    )
    
    # Display results
    print(f"\n📊 AUTO SELECTED:")
    print(f"   Tier: {result.tier_used.value}")
    print(f"   Coverage: {result.coverage:.1f}%")
    print(f"   Fields filled: {result.filled_fields}/{result.total_fields}")
    print(f"   Cost: ${result.cost_estimate:.4f}")
    
    return result

def test_cost_estimation(pdf_path: str):
    """Test cost estimation."""
    print(f"\n{'=' * 70}")
    print(f"💰 COST ESTIMATION")
    print("=" * 70)
    
    from tiered_filling_system import tiered_system
    
    # Read PDF
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        print(f"❌ File not found: {pdf_path}")
        return
    
    with open(pdf_path, 'rb') as f:
        pdf_bytes = f.read()
    
    # Estimate costs
    costs = tiered_system.estimate_cost(pdf_bytes, tier="auto")
    
    print(f"\n📊 Cost Estimates:")
    for tier, cost in costs.items():
        if cost is not None:
            print(f"   {tier.upper()}: ${cost:.4f}")
        else:
            print(f"   {tier.upper()}: Not available")

def main():
    """Run all tier tests."""
    if len(sys.argv) < 2:
        print("Usage: python test_all_three_tiers.py <pdf_path>")
        print(f"Example: python test_all_three_tiers.py '{TEST_PDF}'")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    print("🚀 TIERED FILLING SYSTEM - FULL TEST")
    print("=" * 70)
    print("This test demonstrates all three tiers:")
    print("  1. TEMPLATE (100% coverage, free)")
    print("  2. FREE (93.8% coverage, free)")
    print("  3. PREMIUM (97-99% coverage, ~$0.20)")
    
    # Test cost estimation first
    test_cost_estimation(pdf_path)
    
    # Test AUTO (best available)
    test_auto_tier(pdf_path)
    
    # Test FREE explicitly
    test_tier("free", pdf_path)
    
    # Test PREMIUM (if available)
    from vision_field_analyzer import vision_analyzer
    if vision_analyzer.is_available():
        test_tier("premium", pdf_path)
    else:
        print("\n⚠️  PREMIUM tier not available (GPT-4 Vision not configured)")
    
    # Test TEMPLATE (if available)
    from template_manager import template_manager
    pdf_path_obj = Path(pdf_path)
    with open(pdf_path_obj, 'rb') as f:
        pdf_bytes = f.read()
    form_id = template_manager.detect_form_type(pdf_bytes)
    if form_id and template_manager.has_template(form_id):
        test_tier("template", pdf_path)
    else:
        print(f"\n⚠️  TEMPLATE tier not available for this form")
        if form_id:
            print(f"      Form type: {form_id}")
            print(f"      Create template with: python create_template.py create {pdf_path} {form_id} '<name>' '<version>'")
    
    print(f"\n{'=' * 70}")
    print("✅ ALL TIER TESTS COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    main()

