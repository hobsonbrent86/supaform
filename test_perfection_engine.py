#!/usr/bin/env python3
"""
Test the PERFECTION ENGINE
Shows what's possible with multi-layer analysis.
"""

import asyncio
import sys
import os
from pathlib import Path
from test_100_percent import COMPREHENSIVE_PROFILE

async def test_perfection():
    """Test the perfection engine with all layers enabled."""
    print("=" * 80)
    print("🎯 PERFECTION ENGINE TEST")
    print("=" * 80)
    print()
    
    # Check if we have OpenAI API key for vision
    has_vision = bool(os.getenv("OPENAI_API_KEY"))
    
    if has_vision:
        print("✅ OpenAI API key found - Vision analysis ENABLED")
    else:
        print("⚠️  No OpenAI API key - Vision analysis DISABLED")
        print("   Set OPENAI_API_KEY in .env to enable GPT-4 Vision")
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
    print("🚀 RUNNING PERFECTION ENGINE")
    print("-" * 80)
    
    # Import perfection engine
    from perfection_engine import perfection_engine
    
    # Run analysis
    mappings, stats = perfection_engine.analyze_and_fill_perfect(
        pdf_bytes=content,
        profile_data=COMPREHENSIVE_PROFILE,
        use_vision=has_vision,  # Enable vision if API key available
        use_spatial=True,       # Always use spatial analysis
        aggressive=True         # Be aggressive with filling
    )
    
    print()
    print("=" * 80)
    print("📊 PERFECTION ENGINE RESULTS")
    print("=" * 80)
    
    print(f"\n📈 COVERAGE:")
    print(f"   Total fields: {stats['total_fields']}")
    print(f"   Mapped fields: {stats['mapped_fields']}")
    print(f"   Coverage: {stats['coverage']:.1f}%")
    print(f"   Unmapped: {stats['unmapped']}")
    
    print(f"\n🔧 BY METHOD:")
    for method, count in stats['by_method'].items():
        pct = (count / stats['mapped_fields'] * 100) if stats['mapped_fields'] > 0 else 0
        print(f"   {method}: {count} ({pct:.1f}%)")
    
    print(f"\n📊 BY CONFIDENCE:")
    for level, count in stats['by_confidence'].items():
        pct = (count / stats['mapped_fields'] * 100) if stats['mapped_fields'] > 0 else 0
        print(f"   {level}: {count} ({pct:.1f}%)")
    
    # Show some example mappings
    print(f"\n🎯 EXAMPLE MAPPINGS (first 10):")
    for i, mapping in enumerate(mappings[:10], 1):
        confidence_icon = "✅" if mapping.overall_confidence >= 0.8 else "⚠️"
        print(f"   {i:2d}. {confidence_icon} {mapping.field_name[:40]}")
        print(f"       → {mapping.profile_field}")
        print(f"       Value: {mapping.fill_value[:40] if mapping.fill_value else 'N/A'}")
        print(f"       Method: {mapping.mapping_method}, Confidence: {mapping.overall_confidence:.2f}")
    
    if len(mappings) > 10:
        print(f"   ... and {len(mappings) - 10} more")
    
    # Final verdict
    print()
    print("=" * 80)
    
    if stats['coverage'] >= 99:
        print("🎉 PERFECT! 99%+ COVERAGE ACHIEVED!")
        print("   This is as good as it gets!")
    elif stats['coverage'] >= 97:
        print("✅ EXCELLENT! 97%+ COVERAGE ACHIEVED!")
        print("   Near-perfect performance!")
    elif stats['coverage'] >= 95:
        print("✅ GREAT! 95%+ COVERAGE ACHIEVED!")
        print("   Very good performance!")
    else:
        print(f"📊 GOOD! {stats['coverage']:.1f}% COVERAGE")
        if not has_vision:
            print("\n💡 TIP: Add OPENAI_API_KEY to enable vision analysis")
            print("   Expected boost: +3-5% coverage")
    
    print("=" * 80)
    
    return stats['coverage'] >= 95

if __name__ == "__main__":
    result = asyncio.run(test_perfection())
    sys.exit(0 if result else 1)

