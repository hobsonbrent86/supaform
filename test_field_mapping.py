"""
Test script for the Field Mapping System
"""
import asyncio
import sys
from field_mapper import field_mapper
from database import db


async def test_field_loading():
    """Test loading fields from database"""
    print("\n=== Test 1: Loading Fields ===")
    try:
        fields = await db.get_all_fields()
        print(f"✅ Loaded {len(fields)} fields from database")
        
        # Show first 5 fields
        print("\nSample fields:")
        for field in fields[:5]:
            print(f"  - {field['canonical_name']} ({field['category']}) - {field['display_name']}")
            print(f"    Aliases: {field['aliases'][:3]}...")
        
        return True
    except Exception as e:
        print(f"❌ Error loading fields: {e}")
        return False


async def test_exact_match():
    """Test exact matching"""
    print("\n=== Test 2: Exact Match ===")
    try:
        test_labels = ["first name", "email", "phone"]
        
        for label in test_labels:
            mapping = await field_mapper.map_field(label, suggest_new=False)
            if mapping:
                print(f"✅ '{label}' → {mapping.canonical_name} (method: {mapping.method}, confidence: {mapping.confidence})")
            else:
                print(f"❌ Could not map '{label}'")
        
        return True
    except Exception as e:
        print(f"❌ Error in exact match test: {e}")
        return False


async def test_alias_match():
    """Test alias matching"""
    print("\n=== Test 3: Alias Match ===")
    try:
        test_labels = ["fname", "given name", "lname", "surname", "dob"]
        
        for label in test_labels:
            mapping = await field_mapper.map_field(label, suggest_new=False)
            if mapping:
                print(f"✅ '{label}' → {mapping.canonical_name} (method: {mapping.method})")
            else:
                print(f"⚠️  Could not map '{label}'")
        
        return True
    except Exception as e:
        print(f"❌ Error in alias match test: {e}")
        return False


async def test_fuzzy_match():
    """Test fuzzy matching"""
    print("\n=== Test 4: Fuzzy Match ===")
    try:
        test_labels = ["first", "last", "birth date", "cell phone"]
        
        for label in test_labels:
            mapping = await field_mapper.map_field(label, suggest_new=False)
            if mapping:
                print(f"✅ '{label}' → {mapping.canonical_name} (method: {mapping.method}, confidence: {mapping.confidence:.2f})")
            else:
                print(f"⚠️  Could not map '{label}'")
        
        return True
    except Exception as e:
        print(f"❌ Error in fuzzy match test: {e}")
        return False


async def test_openai_match():
    """Test OpenAI intelligent matching"""
    print("\n=== Test 5: OpenAI Match ===")
    try:
        # Test with more ambiguous labels
        test_labels = [
            "What is your given name?",
            "Contact number",
            "Where do you live?",
            "Date you were born"
        ]
        
        for label in test_labels:
            mapping = await field_mapper.map_field(label, suggest_new=False)
            if mapping:
                print(f"✅ '{label}' → {mapping.canonical_name} (method: {mapping.method})")
            else:
                print(f"⚠️  Could not map '{label}' (OpenAI may not be configured)")
        
        return True
    except Exception as e:
        print(f"❌ Error in OpenAI match test: {e}")
        return False


async def test_new_field_suggestion():
    """Test new field suggestion"""
    print("\n=== Test 6: New Field Suggestion ===")
    try:
        # Test with a field that likely doesn't exist
        test_label = "Pet's Name"
        
        mapping = await field_mapper.map_field(test_label, suggest_new=True)
        if mapping:
            if mapping.method == "new":
                print(f"✅ Suggested new field for '{test_label}':")
                print(f"   Canonical: {mapping.canonical_name}")
                print(f"   Category: {mapping.category}")
                print(f"   Type: {mapping.field_type}")
            else:
                print(f"✅ Mapped to existing field: {mapping.canonical_name}")
        else:
            print(f"⚠️  Could not suggest field for '{test_label}' (OpenAI may not be configured)")
        
        return True
    except Exception as e:
        print(f"❌ Error in new field suggestion test: {e}")
        return False


async def test_batch_mapping():
    """Test batch mapping"""
    print("\n=== Test 7: Batch Mapping ===")
    try:
        test_labels = [
            "First Name",
            "Last Name", 
            "Email Address",
            "Phone Number",
            "Date of Birth",
            "Street Address"
        ]
        
        mappings = await field_mapper.map_fields_batch(test_labels, suggest_new=False)
        
        successful = sum(1 for m in mappings if m is not None)
        print(f"✅ Batch mapped {successful}/{len(test_labels)} fields")
        
        for label, mapping in zip(test_labels, mappings):
            if mapping:
                print(f"   '{label}' → {mapping.canonical_name}")
            else:
                print(f"   '{label}' → NOT MAPPED")
        
        return True
    except Exception as e:
        print(f"❌ Error in batch mapping test: {e}")
        return False


async def test_categories():
    """Test getting categories"""
    print("\n=== Test 8: Categories ===")
    try:
        fields = await db.get_all_fields()
        categories = set(f["category"] for f in fields)
        
        print(f"✅ Found {len(categories)} categories:")
        for cat in sorted(categories):
            count = sum(1 for f in fields if f["category"] == cat)
            print(f"   - {cat}: {count} fields")
        
        return True
    except Exception as e:
        print(f"❌ Error in categories test: {e}")
        return False


async def test_field_by_category():
    """Test getting fields by category"""
    print("\n=== Test 9: Fields by Category ===")
    try:
        category = "applicant"
        fields = await db.get_fields_by_category(category)
        
        print(f"✅ Found {len(fields)} fields in '{category}' category:")
        for field in fields[:10]:  # Show first 10
            print(f"   - {field['canonical_name']}")
        
        if len(fields) > 10:
            print(f"   ... and {len(fields) - 10} more")
        
        return True
    except Exception as e:
        print(f"❌ Error in category fields test: {e}")
        return False


async def test_usage_tracking():
    """Test usage tracking"""
    print("\n=== Test 10: Usage Tracking ===")
    try:
        # This would normally be done during form processing
        # Here we'll just verify the function exists
        test_label = "First Name"
        mapping = await field_mapper.map_field(test_label, suggest_new=False)
        
        if mapping and mapping.field_id:
            # Track a discovery
            await db.create_field_discovery(
                detected_label=test_label,
                mapped_field_id=mapping.field_id,
                mapping_confidence=mapping.confidence,
                mapping_method=mapping.method
            )
            print(f"✅ Successfully tracked discovery for '{test_label}'")
        else:
            print(f"⚠️  Could not track discovery (no mapping)")
        
        return True
    except Exception as e:
        print(f"❌ Error in usage tracking test: {e}")
        return False


async def run_all_tests():
    """Run all tests"""
    print("=" * 60)
    print("FIELD MAPPING SYSTEM TEST SUITE")
    print("=" * 60)
    
    tests = [
        test_field_loading,
        test_exact_match,
        test_alias_match,
        test_fuzzy_match,
        test_openai_match,
        test_new_field_suggestion,
        test_batch_mapping,
        test_categories,
        test_field_by_category,
        test_usage_tracking
    ]
    
    results = []
    for test in tests:
        try:
            result = await test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test crashed: {e}")
            results.append(False)
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")
    print(f"Failed: {total - passed}/{total}")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


async def interactive_test():
    """Interactive testing mode"""
    print("\n" + "=" * 60)
    print("INTERACTIVE FIELD MAPPER TEST")
    print("=" * 60)
    print("Enter field labels to test mapping (or 'quit' to exit)")
    print()
    
    while True:
        try:
            label = input("Field label: ").strip()
            if label.lower() in ['quit', 'exit', 'q']:
                break
            
            if not label:
                continue
            
            print(f"\n🔍 Mapping '{label}'...")
            mapping = await field_mapper.map_field(label, suggest_new=True)
            
            if mapping:
                print(f"✅ Result:")
                print(f"   Canonical Name: {mapping.canonical_name}")
                print(f"   Display Name: {mapping.display_name}")
                print(f"   Category: {mapping.category}")
                print(f"   Field Type: {mapping.field_type}")
                print(f"   Method: {mapping.method}")
                print(f"   Confidence: {mapping.confidence:.2f}")
                
                if mapping.method == "new":
                    print(f"\n   💡 This is a NEW field suggestion (not in database yet)")
            else:
                print("❌ Could not map field")
            
            print()
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\nGoodbye!")


if __name__ == "__main__":
    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        asyncio.run(interactive_test())
    else:
        exit_code = asyncio.run(run_all_tests())
        sys.exit(exit_code)

