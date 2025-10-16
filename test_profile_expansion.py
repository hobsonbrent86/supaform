#!/usr/bin/env python3
"""
Test script for profile expansion feature.
"""
from profile_expander import profile_expander

def test_profile_expansion():
    """Test profile expansion functionality."""
    
    print("=" * 80)
    print("🧪 TESTING PROFILE EXPANSION")
    print("=" * 80)
    
    # Simulate detected labels from a form
    detected_labels = [
        "First Name",
        "Last Name",
        "Alien Registration Number",
        "Country of Citizenship",
        "Port of Entry",
        "Employment History",
        "field_1",  # Should be filtered
        "Box",      # Should be filtered
        "See Instructions",  # Should be filtered
        "Previous Addresses",
        "Travel History",
        "Sponsor Name",
        "Date of Marriage",
    ]
    
    # Simulate existing profile fields
    existing_fields = {
        'first_name', 'last_name', 'email', 'phone_mobile',
        'street_address_1', 'city', 'state', 'zip_code'
    }
    
    # Simulate unmatched labels
    unmatched = [
        "Alien Registration Number",
        "Country of Citizenship",
        "Port of Entry",
        "Employment History",
        "field_1",
        "Box",
        "See Instructions",
        "Previous Addresses",
        "Travel History",
        "Sponsor Name",
        "Date of Marriage",
    ]
    
    print(f"\n📋 Input:")
    print(f"   Detected labels: {len(detected_labels)}")
    print(f"   Existing profile fields: {len(existing_fields)}")
    print(f"   Unmatched labels: {len(unmatched)}")
    
    # Get suggestions
    suggestions = profile_expander.suggest_new_fields(
        detected_labels=detected_labels,
        existing_profile_fields=existing_fields,
        unmatched_labels=unmatched
    )
    
    print(f"\n💡 SUGGESTIONS ({len(suggestions)}):")
    
    # Group by category
    by_category = {}
    for suggestion in suggestions:
        category = suggestion['category']
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(suggestion)
    
    for category, fields in sorted(by_category.items()):
        print(f"\n   📁 {category.upper()} ({len(fields)} fields):")
        for field in fields:
            print(f"      ✅ {field['field_name']}")
            print(f"         Display: {field['display_name']}")
            print(f"         Original: '{field['original_label']}'")
    
    print(f"\n📊 STATISTICS:")
    print(f"   Total suggestions: {len(suggestions)}")
    print(f"   Filtered out: {len(unmatched) - len(suggestions)}")
    print(f"   Categories: {len(by_category)}")
    
    # Test normalization
    print(f"\n🔧 FIELD NAME NORMALIZATION TESTS:")
    test_labels = [
        "Alien Registration Number (A-Number)",
        "Date of Birth (MM/DD/YYYY)",
        "Emergency Contact's Phone Number",
        "Mother's Maiden Name",
    ]
    
    for label in test_labels:
        normalized = profile_expander.normalize_field_name(label)
        print(f"   '{label}'")
        print(f"   → '{normalized}'")
    
    print(f"\n{'=' * 80}")
    print(f"✅ TEST COMPLETE")
    print(f"{'=' * 80}")

if __name__ == "__main__":
    test_profile_expansion()


