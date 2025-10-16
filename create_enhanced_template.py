#!/usr/bin/env python3
"""
Enhanced Template Creator - Extracts EVERYTHING from PDFs
This creates future-proof templates with coordinates, field types, and metadata
"""

import sys
import logging
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import fitz  # PyMuPDF

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


class EnhancedTemplateCreator:
    """Creates rich templates with coordinates and metadata"""
    
    def __init__(self):
        self.field_type_map = {
            0: "unknown",
            1: "button",
            2: "text",
            3: "choice",
            4: "signature"
        }
    
    def create_from_pdf(
        self,
        pdf_path: str,
        form_id: str,
        form_name: str,
        version: str
    ) -> Dict[str, Any]:
        """
        Extract EVERYTHING from a PDF form.
        
        Returns a future-proof template with:
        - AcroForm field names (for digital PDFs)
        - Coordinates (for image forms)
        - Field types (text, checkbox, etc.)
        - Page layout (dimensions, page count)
        - Validation hints (max length, etc.)
        """
        
        logger.info("=" * 70)
        logger.info(f"📋 CREATING ENHANCED TEMPLATE FOR: {form_id.upper()}")
        logger.info("=" * 70)
        
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            logger.error(f"❌ File not found: {pdf_path}")
            return None
        
        doc = fitz.open(pdf_path)
        logger.info(f"📄 Loaded PDF: {pdf_path.name}")
        logger.info(f"📐 Dimensions: {doc[0].rect.width} x {doc[0].rect.height} points")
        logger.info(f"📚 Pages: {len(doc)}")
        
        # Extract form dimensions
        first_page = doc[0]
        dimensions = {
            "width": round(first_page.rect.width, 2),
            "height": round(first_page.rect.height, 2),
            "pages": len(doc),
            "orientation": "portrait" if first_page.rect.height > first_page.rect.width else "landscape"
        }
        
        # Extract all fields with full metadata
        logger.info("\n🔍 Extracting fields with coordinates...")
        fields = []
        field_count = 0
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            
            for widget in page.widgets():
                if not widget.field_name:
                    continue
                
                field_count += 1
                
                # Get field rect
                rect = widget.rect
                
                # Get field type
                field_type_int = widget.field_type
                field_type = self.field_type_map.get(field_type_int, "unknown")
                
                # Special handling for checkboxes/radios
                if widget.field_type == 1:  # Button
                    if widget.field_flags & 32768:  # Radio button
                        field_type = "radio"
                    else:
                        field_type = "checkbox"
                
                # Extract field value/properties
                field_value = widget.field_value or ""
                field_label = widget.field_label or ""
                
                # Parse field name to profile field (basic - can enhance)
                profile_field = self._parse_field_name(widget.field_name)
                
                field_data = {
                    "field_id": f"field_{field_count}",
                    "acroform_name": widget.field_name,
                    "profile_field": profile_field,
                    "field_type": field_type,
                    "label": field_label,
                    "page": page_num + 1,  # 1-indexed for humans
                    "bbox": {
                        "x": round(rect.x0, 2),
                        "y": round(rect.y0, 2),
                        "width": round(rect.width, 2),
                        "height": round(rect.height, 2)
                    },
                    "properties": {
                        "max_length": widget.text_maxlen if hasattr(widget, 'text_maxlen') else None,
                        "multiline": bool(widget.field_flags & 4096) if field_type == "text" else False,
                        "required": bool(widget.field_flags & 2),
                        "readonly": bool(widget.field_flags & 1)
                    }
                }
                
                # Add validation hints based on field name
                field_data["validation"] = self._get_validation_hints(widget.field_name)
                
                fields.append(field_data)
        
        logger.info(f"✅ Extracted {field_count} fields with full metadata")
        
        # Calculate coverage
        mapped_count = sum(1 for f in fields if f["profile_field"])
        coverage = (mapped_count / field_count * 100) if field_count > 0 else 0
        
        logger.info(f"\n📊 Mapping Results:")
        logger.info(f"   Total fields: {field_count}")
        logger.info(f"   Mapped: {mapped_count} ({coverage:.1f}%)")
        logger.info(f"   Unmapped: {field_count - mapped_count}")
        
        # Group fields by section (based on page for now)
        sections = []
        for page_num in range(1, len(doc) + 1):
            page_fields = [f["field_id"] for f in fields if f["page"] == page_num]
            if page_fields:
                sections.append({
                    "id": f"page_{page_num}",
                    "name": f"Page {page_num}",
                    "page": page_num,
                    "fields": page_fields
                })
        
        # Build enhanced template
        template = {
            "form_id": form_id,
            "form_name": form_name,
            "version": version,
            "form_type": "pdf_acroform",
            "total_fields": field_count,
            "dimensions": dimensions,
            "fields": fields,
            "sections": sections,
            "metadata": {
                "source_file": pdf_path.name,
                "coverage": coverage,
                "mapped_fields": mapped_count,
                "unmapped_fields": field_count - mapped_count,
                "created_by": "enhanced_template_creator",
                "created_at": datetime.now().isoformat(),
                "supports_images": True,  # Has coordinates!
                "has_coordinates": True
            }
        }
        
        return template
    
    def _parse_field_name(self, field_name: str) -> Optional[str]:
        """Basic field name parsing - can be enhanced"""
        from acroform_field_parser import acroform_parser
        
        try:
            return acroform_parser.match_to_profile(field_name)
        except:
            # Fallback to simple matching
            name_lower = field_name.lower()
            
            if 'familyname' in name_lower or 'lastname' in name_lower:
                return 'applicant.last_name'
            elif 'givenname' in name_lower or 'firstname' in name_lower:
                return 'applicant.first_name'
            elif 'middlename' in name_lower:
                return 'applicant.middle_name'
            elif 'dateofbirth' in name_lower or 'dob' in name_lower:
                return 'applicant.date_of_birth'
            elif 'ssn' in name_lower or 'socialsecurity' in name_lower:
                return 'applicant.ssn'
            elif 'email' in name_lower:
                return 'applicant.email'
            elif 'phone' in name_lower or 'telephone' in name_lower:
                return 'applicant.phone_mobile'
            
            return None
    
    def _get_validation_hints(self, field_name: str) -> Dict[str, Any]:
        """Infer validation rules from field name"""
        name_lower = field_name.lower()
        hints = {}
        
        if 'ssn' in name_lower or 'socialsecurity' in name_lower:
            hints['format'] = 'SSN'
            hints['pattern'] = r'^\d{3}-?\d{2}-?\d{4}$'
            hints['example'] = '123-45-6789'
        
        elif 'phone' in name_lower or 'telephone' in name_lower:
            hints['format'] = 'phone'
            hints['pattern'] = r'^\d{3}-?\d{3}-?\d{4}$'
            hints['example'] = '555-123-4567'
        
        elif 'email' in name_lower:
            hints['format'] = 'email'
            hints['pattern'] = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        elif 'dateofbirth' in name_lower or 'dob' in name_lower or 'date' in name_lower:
            hints['format'] = 'date'
            hints['pattern'] = r'^\d{2}/\d{2}/\d{4}$'
            hints['example'] = 'MM/DD/YYYY'
        
        elif 'zip' in name_lower or 'postal' in name_lower:
            hints['format'] = 'zipcode'
            hints['pattern'] = r'^\d{5}(-\d{4})?$'
            hints['example'] = '12345'
        
        return hints
    
    def save_template(self, template: Dict[str, Any], output_dir: str = "templates") -> bool:
        """Save enhanced template to JSON"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        template_file = output_path / f"{template['form_id']}.json"
        
        try:
            with open(template_file, 'w') as f:
                json.dump(template, f, indent=2)
            
            logger.info(f"\n✅ Enhanced template saved: {template_file}")
            logger.info(f"   📊 {template['total_fields']} fields")
            logger.info(f"   📐 With coordinates: YES")
            logger.info(f"   🎯 Coverage: {template['metadata']['coverage']:.1f}%")
            logger.info(f"   🖼️  Image form support: YES")
            
            return True
        except Exception as e:
            logger.error(f"❌ Failed to save template: {e}")
            return False


def main():
    """CLI interface"""
    if len(sys.argv) < 5:
        print("ENHANCED TEMPLATE CREATOR")
        print("=" * 70)
        print("\nUsage:")
        print("  python3 create_enhanced_template.py <pdf> <form_id> <name> <version>")
        print("\nExample:")
        print("  python3 create_enhanced_template.py i-130.pdf i-130 'I-130 Petition' '12/11/17'")
        print("\nFeatures:")
        print("  ✅ Extracts AcroForm field names")
        print("  ✅ Captures x,y coordinates for ALL fields")
        print("  ✅ Detects field types (text, checkbox, etc.)")
        print("  ✅ Includes validation hints")
        print("  ✅ Future-proof for image forms")
        return
    
    pdf_path = sys.argv[1]
    form_id = sys.argv[2]
    form_name = sys.argv[3]
    version = sys.argv[4]
    
    creator = EnhancedTemplateCreator()
    template = creator.create_from_pdf(pdf_path, form_id, form_name, version)
    
    if template:
        creator.save_template(template)
    else:
        logger.error("❌ Failed to create template")
        sys.exit(1)


if __name__ == "__main__":
    main()

