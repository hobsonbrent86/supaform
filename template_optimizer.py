#!/usr/bin/env python3
"""
Template Optimizer - Help ensure templates are mapped correctly

This tool helps you:
1. Analyze unmapped fields
2. Suggest mappings based on context
3. Interactively enhance templates
4. Validate template quality
"""

import sys
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import fitz  # PyMuPDF

class TemplateOptimizer:
    """Optimize and validate template mappings"""
    
    def __init__(self, template_path: str, pdf_path: Optional[str] = None):
        self.template_path = Path(template_path)
        self.pdf_path = Path(pdf_path) if pdf_path else None
        self.template = self._load_template()
        self.pdf_doc = fitz.open(self.pdf_path) if self.pdf_path else None
        
    def _load_template(self) -> Dict:
        """Load template JSON"""
        with open(self.template_path, 'r') as f:
            return json.load(f)
    
    def _save_template(self):
        """Save updated template"""
        with open(self.template_path, 'w') as f:
            json.dump(self.template, f, indent=2)
        print(f"✅ Template saved: {self.template_path}")
    
    def analyze(self):
        """Analyze template and show unmapped fields with context"""
        print("\n" + "="*70)
        print(f"📊 TEMPLATE ANALYSIS: {self.template['form_id'].upper()}")
        print("="*70)
        
        # Get stats
        if 'fields' in self.template:
            # Enhanced template format
            total_fields = len(self.template['fields'])
            mapped_fields = sum(1 for f in self.template['fields'] if f.get('profile_field'))
            unmapped = [f for f in self.template['fields'] if not f.get('profile_field')]
        else:
            # Simple template format
            total_fields = self.template.get('total_fields', 0)
            mapped_fields = len(self.template.get('field_mappings', {}))
            unmapped = []
        
        coverage = (mapped_fields / total_fields * 100) if total_fields > 0 else 0
        
        print(f"\n📈 Coverage: {coverage:.1f}%")
        print(f"   Total fields: {total_fields}")
        print(f"   Mapped: {mapped_fields}")
        print(f"   Unmapped: {len(unmapped)}")
        
        if not unmapped:
            print("\n🎉 Perfect! All fields are mapped.")
            return
        
        # Analyze unmapped fields
        print(f"\n⚠️  UNMAPPED FIELDS ({len(unmapped)}):")
        print("-" * 70)
        
        for idx, field in enumerate(unmapped[:20], 1):  # Show first 20
            field_name = field.get('acroform_name', 'unknown')
            page = field.get('page', '?')
            
            # Try to get context from PDF
            context = self._get_field_context(field_name, page) if self.pdf_doc else None
            
            # Suggest mapping
            suggestion = self._suggest_mapping(field_name, context)
            
            print(f"\n{idx}. {field_name}")
            print(f"   Page: {page}")
            if context:
                print(f"   Context: {context}")
            if suggestion:
                print(f"   💡 Suggested: {suggestion}")
    
    def _get_field_context(self, field_name: str, page: int) -> Optional[str]:
        """Get text context around a field"""
        if not self.pdf_doc or page < 1:
            return None
        
        try:
            page_obj = self.pdf_doc[page - 1]
            
            # Find widget
            for widget in page_obj.widgets():
                if widget.field_name == field_name:
                    # Get text near the field
                    rect = widget.rect
                    # Expand rect to left to catch labels
                    search_rect = fitz.Rect(
                        max(0, rect.x0 - 150),
                        max(0, rect.y0 - 10),
                        rect.x0,
                        rect.y1 + 10
                    )
                    
                    text = page_obj.get_text("text", clip=search_rect)
                    # Clean up
                    text = ' '.join(text.split())
                    return text[:100] if text else None
        except:
            pass
        
        return None
    
    def _suggest_mapping(self, field_name: str, context: Optional[str] = None) -> Optional[str]:
        """Suggest a profile field mapping"""
        
        # Check field name patterns
        name_lower = field_name.lower()
        
        # Name fields
        if any(x in name_lower for x in ['familyname', 'lastname', 'surname']):
            return 'applicant.last_name'
        elif any(x in name_lower for x in ['givenname', 'firstname', 'fname']):
            return 'applicant.first_name'
        elif any(x in name_lower for x in ['middlename', 'mname']):
            return 'applicant.middle_name'
        
        # Identity
        elif any(x in name_lower for x in ['ssn', 'socialsecurity']):
            return 'applicant.ssn'
        elif any(x in name_lower for x in ['dob', 'dateofbirth', 'birthdate']):
            return 'applicant.date_of_birth'
        
        # Contact
        elif 'email' in name_lower:
            return 'applicant.email'
        elif any(x in name_lower for x in ['phone', 'telephone', 'mobile']):
            return 'applicant.phone_mobile'
        
        # Address
        elif any(x in name_lower for x in ['street', 'address1', 'addressline1']):
            return 'applicant.street_address_1'
        elif any(x in name_lower for x in ['address2', 'addressline2', 'apt', 'unit']):
            return 'applicant.street_address_2'
        elif 'city' in name_lower:
            return 'applicant.city'
        elif 'state' in name_lower and 'country' not in name_lower:
            return 'applicant.state'
        elif any(x in name_lower for x in ['zip', 'postal']):
            return 'applicant.zip_code'
        
        # Now check context if available
        if context:
            context_lower = context.lower()
            
            # Name in context
            if 'first name' in context_lower or 'given name' in context_lower:
                return 'applicant.first_name'
            elif 'last name' in context_lower or 'family name' in context_lower or 'surname' in context_lower:
                return 'applicant.last_name'
            elif 'middle name' in context_lower:
                return 'applicant.middle_name'
            
            # Identity
            elif 'social security' in context_lower or 'ssn' in context_lower:
                return 'applicant.ssn'
            elif 'date of birth' in context_lower or 'birth date' in context_lower:
                return 'applicant.date_of_birth'
            
            # Contact
            elif 'email' in context_lower:
                return 'applicant.email'
            elif 'phone' in context_lower or 'telephone' in context_lower:
                return 'applicant.phone_mobile'
            
            # Address
            elif 'street' in context_lower or 'address line 1' in context_lower:
                return 'applicant.street_address_1'
            elif 'apt' in context_lower or 'unit' in context_lower or 'address line 2' in context_lower:
                return 'applicant.street_address_2'
            elif 'city' in context_lower:
                return 'applicant.city'
            elif 'state' in context_lower and 'country' not in context_lower:
                return 'applicant.state'
            elif 'zip' in context_lower or 'postal' in context_lower:
                return 'applicant.zip_code'
        
        return None
    
    def enhance_interactive(self):
        """Interactively enhance template with suggestions"""
        print("\n" + "="*70)
        print(f"🔧 INTERACTIVE ENHANCEMENT: {self.template['form_id'].upper()}")
        print("="*70)
        
        # Get unmapped fields
        if 'fields' in self.template:
            unmapped = [f for f in self.template['fields'] if not f.get('profile_field')]
        else:
            print("❌ This template format doesn't support interactive enhancement.")
            print("   Please use an enhanced template.")
            return
        
        if not unmapped:
            print("\n✅ All fields are already mapped!")
            return
        
        print(f"\n📝 Found {len(unmapped)} unmapped fields")
        print("\nCommands:")
        print("  <number> <profile_field> - Map field to profile field")
        print("  s - Skip current field")
        print("  a - Auto-map all with suggestions")
        print("  q - Quit and save")
        print("  ? - Show available profile fields")
        
        changes_made = 0
        
        for idx, field in enumerate(unmapped, 1):
            field_name = field.get('acroform_name', 'unknown')
            page = field.get('page', '?')
            
            print(f"\n{'='*70}")
            print(f"Field {idx}/{len(unmapped)}")
            print(f"Name: {field_name}")
            print(f"Page: {page}")
            
            # Get context
            context = self._get_field_context(field_name, page) if self.pdf_doc else None
            if context:
                print(f"Context: {context}")
            
            # Get suggestion
            suggestion = self._suggest_mapping(field_name, context)
            if suggestion:
                print(f"💡 Suggestion: {suggestion}")
            
            while True:
                cmd = input(f"\n[{idx}/{len(unmapped)}] > ").strip()
                
                if cmd.lower() == 'q':
                    if changes_made > 0:
                        self._save_template()
                        self._update_coverage()
                    print(f"\n✅ Made {changes_made} changes")
                    return
                
                elif cmd.lower() == 's':
                    break
                
                elif cmd.lower() == 'a':
                    # Auto-map all with suggestions
                    auto_mapped = 0
                    for f in unmapped[idx-1:]:
                        fname = f.get('acroform_name', '')
                        fpage = f.get('page', 1)
                        ctx = self._get_field_context(fname, fpage) if self.pdf_doc else None
                        sug = self._suggest_mapping(fname, ctx)
                        if sug:
                            f['profile_field'] = sug
                            auto_mapped += 1
                    
                    print(f"✅ Auto-mapped {auto_mapped} fields")
                    changes_made += auto_mapped
                    self._save_template()
                    self._update_coverage()
                    return
                
                elif cmd == '?':
                    self._show_profile_fields()
                    continue
                
                elif cmd.strip():
                    # Accept suggestion with just Enter if suggestion exists
                    if cmd == '' and suggestion:
                        profile_field = suggestion
                    else:
                        profile_field = cmd.strip()
                    
                    # Validate profile field format
                    if '.' not in profile_field:
                        print("❌ Profile field should be in format: category.field")
                        print("   Example: applicant.last_name")
                        continue
                    
                    # Apply mapping
                    field['profile_field'] = profile_field
                    changes_made += 1
                    print(f"✅ Mapped: {field_name} → {profile_field}")
                    break
        
        if changes_made > 0:
            self._save_template()
            self._update_coverage()
        
        print(f"\n✅ Enhancement complete! Made {changes_made} changes")
    
    def _update_coverage(self):
        """Recalculate and update coverage in metadata"""
        if 'fields' in self.template:
            total = len(self.template['fields'])
            mapped = sum(1 for f in self.template['fields'] if f.get('profile_field'))
            coverage = (mapped / total * 100) if total > 0 else 0
            
            if 'metadata' not in self.template:
                self.template['metadata'] = {}
            
            self.template['metadata']['coverage'] = coverage
            self.template['metadata']['mapped_fields'] = mapped
            self.template['metadata']['unmapped_fields'] = total - mapped
    
    def _show_profile_fields(self):
        """Show available profile field categories"""
        print("\n" + "="*70)
        print("AVAILABLE PROFILE FIELDS")
        print("="*70)
        print("""
applicant.first_name
applicant.middle_name
applicant.last_name
applicant.full_name
applicant.date_of_birth
applicant.ssn
applicant.email
applicant.phone_mobile
applicant.phone_home
applicant.street_address_1
applicant.street_address_2
applicant.city
applicant.state
applicant.zip_code
applicant.country
applicant.gender
applicant.marital_status
applicant.citizenship
applicant.alien_number

spouse.first_name
spouse.last_name
spouse.date_of_birth
spouse.ssn

employer.name
employer.address
employer.phone
employer.ein

Use format: category.field_name
""")
    
    def auto_enhance(self):
        """Automatically enhance with all suggestions"""
        print("\n" + "="*70)
        print(f"🤖 AUTO-ENHANCING: {self.template['form_id'].upper()}")
        print("="*70)
        
        if 'fields' not in self.template:
            print("❌ This template format doesn't support auto-enhancement.")
            return
        
        unmapped = [f for f in self.template['fields'] if not f.get('profile_field')]
        
        if not unmapped:
            print("\n✅ All fields already mapped!")
            return
        
        mapped_count = 0
        
        for field in unmapped:
            field_name = field.get('acroform_name', '')
            page = field.get('page', 1)
            
            # Get context and suggestion
            context = self._get_field_context(field_name, page) if self.pdf_doc else None
            suggestion = self._suggest_mapping(field_name, context)
            
            if suggestion:
                field['profile_field'] = suggestion
                mapped_count += 1
                print(f"✅ {field_name} → {suggestion}")
        
        if mapped_count > 0:
            self._update_coverage()
            self._save_template()
            print(f"\n🎉 Auto-mapped {mapped_count} fields!")
            
            # Show new coverage
            total = len(self.template['fields'])
            mapped = sum(1 for f in self.template['fields'] if f.get('profile_field'))
            coverage = (mapped / total * 100) if total > 0 else 0
            print(f"📊 New coverage: {coverage:.1f}%")
        else:
            print("\n😕 No automatic mappings found. Try interactive mode.")


def main():
    if len(sys.argv) < 2:
        print("""
TEMPLATE OPTIMIZER
==================

Helps ensure templates are mapped correctly.

Usage:
  python3 template_optimizer.py <command> <template.json> [pdf_path]

Commands:
  analyze    - Show unmapped fields with suggestions
  enhance    - Interactive enhancement mode
  auto       - Auto-enhance with suggestions
  
Examples:
  # Analyze template
  python3 template_optimizer.py analyze templates/w-4.json downloaded_forms/w-4.pdf
  
  # Interactive enhancement
  python3 template_optimizer.py enhance templates/w-4.json downloaded_forms/w-4.pdf
  
  # Auto-enhance
  python3 template_optimizer.py auto templates/w-4.json downloaded_forms/w-4.pdf
""")
        return
    
    command = sys.argv[1].lower()
    template_path = sys.argv[2] if len(sys.argv) > 2 else None
    pdf_path = sys.argv[3] if len(sys.argv) > 3 else None
    
    if not template_path:
        print("❌ Please provide template path")
        return
    
    optimizer = TemplateOptimizer(template_path, pdf_path)
    
    if command == 'analyze':
        optimizer.analyze()
    elif command == 'enhance':
        optimizer.enhance_interactive()
    elif command == 'auto':
        optimizer.auto_enhance()
    else:
        print(f"❌ Unknown command: {command}")


if __name__ == "__main__":
    main()

