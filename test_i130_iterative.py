#!/usr/bin/env python3
"""
Automated testing script for i-130 form.
Tests detection and matching iteratively to reach 90% coverage.
"""
import sys
import json
from pathlib import Path
from advanced_form_detector import AdvancedFormDetector

def test_i130_detection():
    """Test i-130 form field detection."""
    print("=" * 80)
    print("🧪 I-130 FORM DETECTION TEST")
    print("=" * 80)
    
    # Load the i-130 form
    form_path = Path("static/i-130 (1).png")
    if not form_path.exists():
        print(f"❌ Form not found: {form_path}")
        return None
    
    with open(form_path, 'rb') as f:
        image_content = f.read()
    
    print(f"✅ Loaded form: {len(image_content)} bytes")
    
    # Initialize detector
    detector = AdvancedFormDetector(
        project_id="chatbot-443918",
        location="us"
    )
    
    # Detect fields
    print("\n🔍 Running detection...")
    fields = detector.detect_all_strategies(
        image_content=image_content,
        layout_processor_id="f0cc77bd3f5a1c00",
        form_processor_id="7329cb40b87389cd"
    )
    
    # Analyze results
    print(f"\n📊 RESULTS:")
    print(f"   Total fields detected: {len(fields)}")
    
    # Group by detection method
    methods = {}
    for field in fields:
        method = field.detection_method
        if method not in methods:
            methods[method] = []
        methods[method].append(field)
    
    print(f"\n📈 BY METHOD:")
    for method, method_fields in methods.items():
        print(f"   {method}: {len(method_fields)} fields")
    
    # Show all labels
    print(f"\n🏷️  ALL DETECTED LABELS:")
    for i, field in enumerate(fields, 1):
        conf_indicator = "✅" if field.confidence > 0.8 else "⚠️"
        print(f"   {i:3d}. {conf_indicator} '{field.label}' (conf: {field.confidence:.2f}, method: {field.detection_method})")
    
    return {
        'total_fields': len(fields),
        'fields': fields,
        'methods': {k: len(v) for k, v in methods.items()}
    }

if __name__ == "__main__":
    result = test_i130_detection()
    if result:
        print(f"\n{'=' * 80}")
        print(f"✅ TEST COMPLETE: {result['total_fields']} fields detected")
        print(f"{'=' * 80}")


