#!/usr/bin/env python3
"""
Auto Template Creator - Uses Google Document AI for initial field detection
Then allows manual refinement in the visual editor.

This is the hybrid approach:
1. Google Vision detects fields + coordinates automatically
2. Save as template with detected fields
3. User refines in manual editor
"""

import sys
import json
from pathlib import Path
from google.cloud import documentai_v1 as documentai
from typing import Dict, List, Any
import os
from dotenv import load_dotenv

load_dotenv()

class AutoTemplateCreator:
    def __init__(self):
        """Initialize Document AI client"""
        self.project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
        self.location = os.getenv('GOOGLE_CLOUD_LOCATION', 'us')
        self.processor_id = os.getenv('GOOGLE_FORM_PROCESSOR_ID')
        
        if not all([self.project_id, self.processor_id]):
            print("⚠️  Missing Google Cloud config. Set GOOGLE_CLOUD_PROJECT and GOOGLE_FORM_PROCESSOR_ID")
            print("   Falling back to basic template creation...")
            self.client = None
        else:
            self.client = documentai.DocumentProcessorServiceClient()
    
    def create_template_from_pdf(self, pdf_path: str, form_id: str = None) -> Dict[str, Any]:
        """
        Create a template by processing PDF with Document AI
        
        Args:
            pdf_path: Path to PDF file
            form_id: Optional form identifier (defaults to filename)
        
        Returns:
            Template dict with auto-detected fields
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        form_id = form_id or pdf_path.stem
        
        print(f"🤖 Auto-detecting fields in {pdf_path.name}...")
        
        # Read PDF
        with open(pdf_path, 'rb') as f:
            pdf_content = f.read()
        
        # Process with Document AI if available
        if self.client:
            fields = self._detect_fields_with_document_ai(pdf_content)
        else:
            fields = []
            print("⚠️  Document AI not available, template will be empty")
        
        # Build template
        template = {
            "form_id": form_id,
            "form_name": form_id.replace('-', ' ').replace('_', ' ').title(),
            "version": "1.0",
            "fields": fields,
            "metadata": {
                "source_file": pdf_path.name,
                "auto_generated": True,
                "method": "document_ai",
                "coverage": self._calculate_coverage(fields),
                "total_fields": len(fields),
                "mapped_fields": len([f for f in fields if f.get('profile_field')]),
                "needs_review": True
            }
        }
        
        return template
    
    def _detect_fields_with_document_ai(self, pdf_content: bytes) -> List[Dict[str, Any]]:
        """Use Document AI to detect form fields"""
        try:
            # Build processor name
            name = self.client.processor_path(
                self.project_id, 
                self.location, 
                self.processor_id
            )
            
            # Process document
            request = documentai.ProcessRequest(
                name=name,
                raw_document=documentai.RawDocument(
                    content=pdf_content,
                    mime_type='application/pdf'
                )
            )
            
            result = self.client.process_document(request=request)
            document = result.document
            
            fields = []
            
            # Extract form fields from pages
            for page_idx, page in enumerate(document.pages, start=1):
                page_height = page.dimension.height
                page_width = page.dimension.width
                
                # Process form fields
                if hasattr(page, 'form_fields'):
                    for form_field in page.form_fields:
                        field_dict = self._extract_field_from_document_ai(
                            form_field, 
                            page_idx, 
                            page_height,
                            page_width
                        )
                        if field_dict:
                            fields.append(field_dict)
                
                # Also check for tables (might contain form fields)
                if hasattr(page, 'tables'):
                    for table in page.tables:
                        table_fields = self._extract_fields_from_table(
                            table, 
                            page_idx, 
                            page_height,
                            page_width
                        )
                        fields.extend(table_fields)
            
            print(f"✅ Detected {len(fields)} fields")
            return fields
            
        except Exception as e:
            print(f"❌ Error with Document AI: {str(e)}")
            return []
    
    def _extract_field_from_document_ai(
        self, 
        form_field, 
        page: int,
        page_height: float,
        page_width: float
    ) -> Dict[str, Any]:
        """Extract field data from Document AI form field"""
        try:
            # Get field name (from field_name or field_value layout)
            field_name = ""
            if hasattr(form_field, 'field_name') and form_field.field_name:
                field_name = form_field.field_name.text_anchor.content.strip()
            
            # Get field value area for bbox
            if not hasattr(form_field, 'field_value') or not form_field.field_value:
                return None
            
            field_value = form_field.field_value
            
            # Get bounding box from layout
            if not hasattr(field_value, 'bounding_poly'):
                return None
            
            bbox = self._get_bbox_from_vertices(
                field_value.bounding_poly.normalized_vertices,
                page_height,
                page_width
            )
            
            # Determine field type
            field_type = self._guess_field_type(field_name, form_field)
            
            # Try to map to profile field
            profile_field = self._auto_map_field(field_name, field_type)
            
            return {
                "form_field_name": field_name or f"field_{len(fields) + 1}",
                "profile_field": profile_field,
                "page": page,
                "type": field_type,
                "bbox": bbox,
                "confidence": getattr(form_field, 'confidence', 0.0),
                "auto_detected": True
            }
            
        except Exception as e:
            print(f"  ⚠️  Error extracting field: {str(e)}")
            return None
    
    def _extract_fields_from_table(
        self,
        table,
        page: int,
        page_height: float,
        page_width: float
    ) -> List[Dict[str, Any]]:
        """Extract potential form fields from tables"""
        fields = []
        
        try:
            # Look for label-value pairs in table cells
            for row in table.body_rows:
                if len(row.cells) >= 2:
                    label_cell = row.cells[0]
                    value_cell = row.cells[1]
                    
                    # Get label text
                    label = ""
                    if hasattr(label_cell, 'layout') and label_cell.layout.text_anchor:
                        label = label_cell.layout.text_anchor.content.strip()
                    
                    # Get value bbox
                    if hasattr(value_cell, 'layout') and value_cell.layout.bounding_poly:
                        bbox = self._get_bbox_from_vertices(
                            value_cell.layout.bounding_poly.normalized_vertices,
                            page_height,
                            page_width
                        )
                        
                        field_type = self._guess_field_type(label, None)
                        profile_field = self._auto_map_field(label, field_type)
                        
                        fields.append({
                            "form_field_name": label or f"table_field_{len(fields) + 1}",
                            "profile_field": profile_field,
                            "page": page,
                            "type": field_type,
                            "bbox": bbox,
                            "auto_detected": True,
                            "source": "table"
                        })
        except Exception as e:
            print(f"  ⚠️  Error extracting from table: {str(e)}")
        
        return fields
    
    def _get_bbox_from_vertices(
        self,
        vertices,
        page_height: float,
        page_width: float
    ) -> Dict[str, float]:
        """Convert normalized vertices to bbox (PDF coordinates - bottom-left origin)"""
        # Get normalized coordinates
        x_coords = [v.x for v in vertices]
        y_coords = [v.y for v in vertices]
        
        # Calculate bbox in normalized coords
        x_min = min(x_coords)
        x_max = max(x_coords)
        y_min = min(y_coords)
        y_max = max(y_coords)
        
        # Convert to PDF coordinates (points, bottom-left origin)
        # Document AI uses top-left origin, PDF uses bottom-left
        x = x_min * page_width
        y = (1 - y_max) * page_height  # Flip Y coordinate
        width = (x_max - x_min) * page_width
        height = (y_max - y_min) * page_height
        
        return {
            "x": round(x, 2),
            "y": round(y, 2),
            "width": round(width, 2),
            "height": round(height, 2)
        }
    
    def _guess_field_type(self, field_name: str, form_field=None) -> str:
        """Guess field type from name and properties"""
        field_name_lower = field_name.lower()
        
        # Check for specific keywords
        if any(word in field_name_lower for word in ['date', 'birth', 'dob']):
            return 'date'
        if any(word in field_name_lower for word in ['email', 'e-mail']):
            return 'email'
        if any(word in field_name_lower for word in ['phone', 'telephone', 'tel', 'cell']):
            return 'phone'
        if any(word in field_name_lower for word in ['ssn', 'social security']):
            return 'ssn'
        if any(word in field_name_lower for word in ['check', 'box']):
            return 'checkbox'
        if any(word in field_name_lower for word in ['amount', 'income', 'wage', 'salary', '$']):
            return 'currency'
        if any(word in field_name_lower for word in ['zip', 'postal']):
            return 'text'
        if any(word in field_name_lower for word in ['signature', 'sign']):
            return 'signature'
        
        # Default to text
        return 'text'
    
    def _auto_map_field(self, field_name: str, field_type: str) -> str:
        """Attempt to automatically map field to profile field"""
        field_name_lower = field_name.lower()
        
        # Common mappings
        mappings = {
            'first name': 'applicant.first_name',
            'firstname': 'applicant.first_name',
            'middle name': 'applicant.middle_name',
            'middlename': 'applicant.middle_name',
            'last name': 'applicant.last_name',
            'lastname': 'applicant.last_name',
            'email': 'applicant.email',
            'phone': 'applicant.phone',
            'ssn': 'applicant.ssn',
            'social security': 'applicant.ssn',
            'date of birth': 'applicant.date_of_birth',
            'dob': 'applicant.date_of_birth',
            'street': 'applicant.street_address_1',
            'address': 'applicant.street_address_1',
            'city': 'applicant.city',
            'state': 'applicant.state',
            'zip': 'applicant.zip_code',
            'postal': 'applicant.zip_code',
        }
        
        # Check for exact or partial matches
        for key, value in mappings.items():
            if key in field_name_lower:
                return value
        
        # No mapping found
        return ""
    
    def _calculate_coverage(self, fields: List[Dict]) -> float:
        """Calculate percentage of fields that have profile mappings"""
        if not fields:
            return 0.0
        
        mapped = len([f for f in fields if f.get('profile_field')])
        return round((mapped / len(fields)) * 100, 1)
    
    def save_template(self, template: Dict[str, Any], output_dir: str = "templates") -> Path:
        """Save template to JSON file"""
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        
        output_path = output_dir / f"{template['form_id']}.json"
        
        with open(output_path, 'w') as f:
            json.dump(template, f, indent=2)
        
        print(f"\n✅ Template saved: {output_path}")
        print(f"   📊 Coverage: {template['metadata']['coverage']}%")
        print(f"   📝 Fields: {template['metadata']['total_fields']}")
        print(f"   ✓ Mapped: {template['metadata']['mapped_fields']}")
        print(f"   ⚠️  Unmapped: {template['metadata']['total_fields'] - template['metadata']['mapped_fields']}")
        print(f"\n🎨 Refine in visual editor:")
        print(f"   http://localhost:8000/static/template-editor-manual.html?form_id={template['form_id']}")
        
        return output_path


def main():
    """CLI entry point"""
    if len(sys.argv) < 2:
        print("Usage: python create_template_auto.py <pdf_path> [form_id]")
        print("\nExample:")
        print("  python create_template_auto.py downloaded_forms/w-4.pdf w-4")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    form_id = sys.argv[2] if len(sys.argv) > 2 else None
    
    creator = AutoTemplateCreator()
    
    try:
        # Create template
        template = creator.create_template_from_pdf(pdf_path, form_id)
        
        # Save template
        creator.save_template(template)
        
        print("\n🎯 Next steps:")
        print("   1. Open the visual editor link above")
        print("   2. Review auto-detected fields")
        print("   3. Fix any incorrect mappings")
        print("   4. Draw boxes for missing fields")
        print("   5. Save the refined template")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()

