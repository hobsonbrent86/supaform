#!/usr/bin/env python3
"""
Migrate Templates from JSON to Supabase
Moves templates from templates/*.json to database
"""

import json
import sys
from pathlib import Path
from database import Database

def migrate_templates():
    """Migrate all JSON templates to database."""
    
    print("=" * 70)
    print("📦 MIGRATING TEMPLATES TO DATABASE")
    print("=" * 70)
    
    # Initialize database
    db = Database()
    
    if not db.client:
        print("❌ Supabase not configured. Please set up Supabase first.")
        sys.exit(1)
    
    # Find all template files
    templates_dir = Path("templates")
    if not templates_dir.exists():
        print(f"❌ Templates directory not found: {templates_dir}")
        sys.exit(1)
    
    template_files = list(templates_dir.glob("*.json"))
    
    if not template_files:
        print("⚠️  No template files found")
        sys.exit(0)
    
    print(f"\n📁 Found {len(template_files)} template file(s)")
    print("-" * 70)
    
    migrated_count = 0
    skipped_count = 0
    error_count = 0
    
    for template_file in template_files:
        form_id = template_file.stem
        print(f"\n🔄 Processing: {form_id}")
        
        try:
            # Load JSON
            with open(template_file, 'r') as f:
                template_data = json.load(f)
            
            print(f"   ✓ Loaded JSON ({template_file.stat().st_size} bytes)")
            
            # Check if already exists
            existing = db.client.table('templates') \
                .select('id') \
                .eq('form_id', form_id) \
                .execute()
            
            if existing.data:
                print(f"   ⏭  Already exists in database (skipping)")
                skipped_count += 1
                continue
            
            # Count mapped fields
            field_mappings = template_data.get('field_mappings', {})
            total_fields = template_data.get('total_fields', len(field_mappings))
            mapped_fields = len(field_mappings)
            
            # Import to database
            response = db.client.rpc('import_template_from_json', {
                'p_form_id': form_id,
                'p_form_name': template_data.get('form_name', form_id.upper()),
                'p_form_version': template_data.get('version', 'Unknown'),
                'p_field_mappings': field_mappings,
                'p_total_fields': total_fields
            }).execute()
            
            template_id = response.data
            
            print(f"   ✅ Imported to database")
            print(f"      Template ID: {template_id}")
            print(f"      Total fields: {total_fields}")
            print(f"      Mapped fields: {mapped_fields}")
            print(f"      Coverage: {(mapped_fields / total_fields * 100) if total_fields > 0 else 0:.1f}%")
            
            migrated_count += 1
            
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
            error_count += 1
            continue
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 MIGRATION SUMMARY")
    print("=" * 70)
    print(f"Total files: {len(template_files)}")
    print(f"✅ Migrated: {migrated_count}")
    print(f"⏭  Skipped: {skipped_count}")
    print(f"❌ Errors: {error_count}")
    print()
    
    if migrated_count > 0:
        print("🎉 Migration complete!")
        print()
        print("Next steps:")
        print("  1. Verify templates in database:")
        print("     python -c \"from database import Database; db = Database(); print(db.supabase.table('templates').select('form_id, form_name, coverage').execute().data)\"")
        print()
        print("  2. Update code to use database instead of JSON files")
        print()
        print("  3. (Optional) Archive JSON files:")
        print(f"     mkdir -p templates_archive && mv templates/*.json templates_archive/")
    else:
        print("ℹ️  No new templates to migrate")

def verify_migration():
    """Verify templates were migrated correctly."""
    
    print("=" * 70)
    print("🔍 VERIFYING MIGRATION")
    print("=" * 70)
    
    db = Database()
    
    # Get all templates from database
    response = db.client.table('templates') \
        .select('form_id, form_name, coverage, is_active, status') \
        .execute()
    
    templates = response.data
    
    if not templates:
        print("❌ No templates found in database")
        return
    
    print(f"\n✅ Found {len(templates)} template(s) in database:\n")
    
    for template in templates:
        status_icon = "✅" if template['is_active'] else "⏸️"
        print(f"{status_icon} {template['form_id']:15s} | {template['form_name']:40s} | {template['coverage']:5.1f}% | {template['status']}")
    
    print()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Migrate templates from JSON to database')
    parser.add_argument('--verify', action='store_true', help='Verify migration instead of migrating')
    
    args = parser.parse_args()
    
    if args.verify:
        verify_migration()
    else:
        migrate_templates()

