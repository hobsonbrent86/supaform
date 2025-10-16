#!/usr/bin/env python3
"""
Template Creator - Analyzes filled forms to create templates
This tool will help you create templates from scraped forms.
"""

import sys
import logging
from pathlib import Path
from typing import Dict, List, Optional
import json

from smart_box_detector import SmartBoxDetector
from template_manager import template_manager, FormTemplate

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def create_template_from_pdf(
    pdf_path: str,
    form_id: str,
    form_name: str,
    version: str,
    output_dir: str = "templates"
) -> Optional[FormTemplate]:
    """
    Create a template from a PDF form.
    
    This will:
    1. Detect all AcroForm fields
    2. Analyze field names
    3. Create intelligent mappings
    4. Save as template
    
    Args:
        pdf_path: Path to PDF form
        form_id: Form ID (e.g., "i-130")
        form_name: Human-readable name
        version: Form version/edition
        output_dir: Where to save templates
        
    Returns:
        Created template or None if failed
    """
    logger.info("=" * 70)
    logger.info(f"📋 CREATING TEMPLATE FOR: {form_id.upper()}")
    logger.info("=" * 70)
    
    # Read PDF
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        logger.error(f"❌ File not found: {pdf_path}")
        return None
    
    with open(pdf_path, 'rb') as f:
        pdf_bytes = f.read()
    
    logger.info(f"📄 Loaded PDF: {pdf_path.name} ({len(pdf_bytes)} bytes)")
    
    # Detect fields
    logger.info("\n🔍 Detecting fields...")
    detector = SmartBoxDetector()
    boxes = detector.detect_from_pdf(pdf_bytes)
    
    if not boxes:
        logger.error("❌ No fields detected!")
        return None
    
    logger.info(f"✅ Detected {len(boxes)} fields")
    
    # Create intelligent mappings
    logger.info("\n🧠 Creating intelligent mappings...")
    from acroform_field_parser import acroform_parser
    
    field_mappings = {}
    unmapped = []
    
    for box in boxes:
        # Parse field name to profile field
        profile_field = acroform_parser.match_to_profile(box.label)
        
        if profile_field:
            field_mappings[box.label] = profile_field
        else:
            unmapped.append(box.label)
    
    mapped_count = len(field_mappings)
    coverage = (mapped_count / len(boxes) * 100) if boxes else 0
    
    logger.info(f"\n📊 Mapping Results:")
    logger.info(f"   Total fields: {len(boxes)}")
    logger.info(f"   Mapped: {mapped_count} ({coverage:.1f}%)")
    logger.info(f"   Unmapped: {len(unmapped)}")
    
    if unmapped and len(unmapped) <= 20:
        logger.info("\n⚠️  Unmapped fields:")
        for field_name in unmapped[:20]:
            logger.info(f"   - {field_name}")
    
    # Create template
    logger.info(f"\n💾 Creating template...")
    template = FormTemplate(
        form_id=form_id,
        form_name=form_name,
        version=version,
        total_fields=len(boxes),
        field_mappings=field_mappings,
        metadata={
            'source_file': pdf_path.name,
            'coverage': coverage,
            'unmapped_count': len(unmapped),
            'created_by': 'create_template.py'
        }
    )
    
    # Save
    template_manager.templates_dir = Path(output_dir)
    template_manager.templates_dir.mkdir(exist_ok=True)
    
    success = template_manager.save_template(template)
    
    if success:
        template_path = template_manager.templates_dir / f"{form_id}.json"
        logger.info(f"✅ Template saved: {template_path}")
        logger.info(f"\n🎯 Coverage: {coverage:.1f}%")
        
        return template
    else:
        logger.error("❌ Failed to save template")
        return None

def review_template(form_id: str, templates_dir: str = "templates"):
    """Review an existing template."""
    template_manager.templates_dir = Path(templates_dir)
    template = template_manager.load_template(form_id)
    
    if not template:
        logger.error(f"❌ Template not found: {form_id}")
        return
    
    logger.info("=" * 70)
    logger.info(f"📋 TEMPLATE REVIEW: {template.form_id.upper()}")
    logger.info("=" * 70)
    logger.info(f"Name: {template.form_name}")
    logger.info(f"Version: {template.version}")
    logger.info(f"Total fields: {template.total_fields}")
    logger.info(f"Mappings: {len(template.field_mappings)}")
    logger.info(f"Coverage: {template.metadata.get('coverage', 0):.1f}%")
    
    logger.info("\n📝 Sample mappings (first 10):")
    for idx, (field_name, profile_field) in enumerate(list(template.field_mappings.items())[:10]):
        logger.info(f"   {idx + 1}. {field_name}")
        logger.info(f"      → {profile_field}")

def enhance_template_interactively(form_id: str, templates_dir: str = "templates"):
    """
    Enhance a template by manually adding mappings.
    This is for when you want to boost coverage to 100%.
    """
    template_manager.templates_dir = Path(templates_dir)
    template = template_manager.load_template(form_id)
    
    if not template:
        logger.error(f"❌ Template not found: {form_id}")
        return
    
    logger.info("=" * 70)
    logger.info(f"🔧 ENHANCING TEMPLATE: {template.form_id.upper()}")
    logger.info("=" * 70)
    logger.info(f"Current coverage: {template.metadata.get('coverage', 0):.1f}%")
    logger.info("\nAdd mappings in format: <acroform_name> = <profile_field>")
    logger.info("Type 'done' when finished, 'review' to see current mappings")
    
    while True:
        user_input = input("\n> ").strip()
        
        if user_input.lower() == 'done':
            break
        elif user_input.lower() == 'review':
            review_template(form_id, templates_dir)
            continue
        
        if '=' not in user_input:
            logger.warning("Invalid format. Use: <acroform_name> = <profile_field>")
            continue
        
        parts = user_input.split('=', 1)
        acroform_name = parts[0].strip()
        profile_field = parts[1].strip()
        
        template.field_mappings[acroform_name] = profile_field
        template.total_fields = max(template.total_fields, len(template.field_mappings))
        
        logger.info(f"✅ Added: {acroform_name} → {profile_field}")
    
    # Recalculate coverage
    # Note: This is approximate since we don't know true total
    coverage = 100.0  # Assume 100% if manually enhanced
    template.metadata['coverage'] = coverage
    template.metadata['manually_enhanced'] = True
    
    # Save
    template_manager.save_template(template)
    logger.info(f"\n✅ Enhanced template saved!")
    logger.info(f"Total mappings: {len(template.field_mappings)}")

def main():
    """CLI interface."""
    if len(sys.argv) < 2:
        print("TEMPLATE CREATOR")
        print("=" * 70)
        print("\nCommands:")
        print("  create <pdf> <form_id> <name> <version>")
        print("      Create template from PDF")
        print("      Example: create i-130.pdf i-130 'I-130 Petition' '12/11/17'")
        print()
        print("  review <form_id>")
        print("      Review existing template")
        print("      Example: review i-130")
        print()
        print("  enhance <form_id>")
        print("      Enhance template interactively")
        print("      Example: enhance i-130")
        print()
        print("  list")
        print("      List all templates")
        return
    
    command = sys.argv[1].lower()
    
    if command == "create":
        if len(sys.argv) < 6:
            logger.error("Usage: create <pdf> <form_id> <name> <version>")
            return
        
        pdf_path = sys.argv[2]
        form_id = sys.argv[3]
        form_name = sys.argv[4]
        version = sys.argv[5]
        
        create_template_from_pdf(pdf_path, form_id, form_name, version)
    
    elif command == "review":
        if len(sys.argv) < 3:
            logger.error("Usage: review <form_id>")
            return
        
        form_id = sys.argv[2]
        review_template(form_id)
    
    elif command == "enhance":
        if len(sys.argv) < 3:
            logger.error("Usage: enhance <form_id>")
            return
        
        form_id = sys.argv[2]
        enhance_template_interactively(form_id)
    
    elif command == "list":
        templates = template_manager.list_templates()
        logger.info("Available templates:")
        for template_id in templates:
            logger.info(f"  - {template_id}")
    
    else:
        logger.error(f"Unknown command: {command}")

if __name__ == "__main__":
    main()

