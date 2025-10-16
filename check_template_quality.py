#!/usr/bin/env python3
"""
Quick script to check template quality across your library
"""

import json
from pathlib import Path

def check_templates():
    """Scan all templates and show quality report"""
    
    templates_dir = Path("templates")
    if not templates_dir.exists():
        print("❌ No templates directory found")
        return
    
    templates = []
    
    for template_file in templates_dir.glob("*.json"):
        try:
            with open(template_file, 'r') as f:
                data = json.load(f)
            
            # Calculate coverage
            if 'fields' in data:
                # Enhanced template
                total = len(data['fields'])
                mapped = sum(1 for f in data['fields'] if f.get('profile_field'))
                coverage = (mapped / total * 100) if total > 0 else 0
            else:
                # Simple template
                total = data.get('total_fields', 0)
                mapped = len(data.get('field_mappings', {}))
                coverage = data.get('metadata', {}).get('coverage', 0)
            
            templates.append({
                'id': data.get('form_id'),
                'name': data.get('form_name'),
                'total': total,
                'mapped': mapped,
                'coverage': coverage,
                'file': template_file.name
            })
        except Exception as e:
            print(f"⚠️  Error reading {template_file}: {e}")
    
    # Sort by coverage
    templates.sort(key=lambda x: x['coverage'])
    
    # Display report
    print("\n" + "="*80)
    print("📊 TEMPLATE QUALITY REPORT")
    print("="*80)
    print()
    
    excellent = [t for t in templates if t['coverage'] >= 95]
    good = [t for t in templates if 85 <= t['coverage'] < 95]
    acceptable = [t for t in templates if 70 <= t['coverage'] < 85]
    poor = [t for t in templates if t['coverage'] < 70]
    
    print(f"📈 Summary:")
    print(f"   Excellent (95-100%): {len(excellent)}")
    print(f"   Good (85-95%):       {len(good)}")
    print(f"   Acceptable (70-85%): {len(acceptable)}")
    print(f"   Poor (<70%):         {len(poor)} ⚠️")
    print()
    
    # Show poor templates first (need attention)
    if poor:
        print("❌ NEEDS OPTIMIZATION (<70% coverage):")
        print("-" * 80)
        for t in poor:
            print(f"   {t['id']:20} {t['coverage']:6.1f}%  ({t['mapped']}/{t['total']} fields)")
            print(f"   → Fix: python3 template_optimizer.py enhance templates/{t['file']} downloaded_forms/{t['id']}.pdf")
        print()
    
    # Show acceptable (could be better)
    if acceptable:
        print("⚠️  COULD BE BETTER (70-85% coverage):")
        print("-" * 80)
        for t in acceptable:
            print(f"   {t['id']:20} {t['coverage']:6.1f}%  ({t['mapped']}/{t['total']} fields)")
        print()
    
    # Show good
    if good:
        print("✅ GOOD (85-95% coverage):")
        print("-" * 80)
        for t in good:
            print(f"   {t['id']:20} {t['coverage']:6.1f}%  ({t['mapped']}/{t['total']} fields)")
        print()
    
    # Show excellent
    if excellent:
        print("🎉 EXCELLENT (95-100% coverage):")
        print("-" * 80)
        for t in excellent:
            print(f"   {t['id']:20} {t['coverage']:6.1f}%  ({t['mapped']}/{t['total']} fields)")
        print()
    
    # Overall stats
    total_templates = len(templates)
    total_fields = sum(t['total'] for t in templates)
    total_mapped = sum(t['mapped'] for t in templates)
    avg_coverage = (total_mapped / total_fields * 100) if total_fields > 0 else 0
    
    print("="*80)
    print(f"📊 Overall Stats:")
    print(f"   Total Templates: {total_templates}")
    print(f"   Total Fields:    {total_fields:,}")
    print(f"   Mapped Fields:   {total_mapped:,}")
    print(f"   Avg Coverage:    {avg_coverage:.1f}%")
    print("="*80)
    print()
    
    # Recommendations
    if poor:
        print("💡 Recommendation: Focus on optimizing these forms first:")
        for t in poor[:3]:
            print(f"   • {t['id']} ({t['coverage']:.0f}% coverage)")
    elif acceptable:
        print("💡 Recommendation: Your poor templates are fixed! Now optimize:")
        for t in acceptable[:3]:
            print(f"   • {t['id']} ({t['coverage']:.0f}% coverage)")
    else:
        print("🎉 All templates are in good shape!")
    print()


if __name__ == "__main__":
    check_templates()

