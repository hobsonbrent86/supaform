#!/usr/bin/env python3
"""
Template Manager - Manages form-specific templates
Templates provide 100% perfect mappings for known forms.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import hashlib

logger = logging.getLogger(__name__)

@dataclass
class FormTemplate:
    """A complete template for a specific form."""
    form_id: str  # e.g., "i-130", "i-485"
    form_name: str  # Human-readable name
    version: str  # Form version/edition date
    total_fields: int
    field_mappings: Dict[str, str]  # acroform_name → profile_field
    metadata: Dict[str, any]
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'FormTemplate':
        return cls(**data)

class TemplateManager:
    """
    Manages form templates for 100% coverage.
    Templates are stored in templates/ directory.
    """
    
    def __init__(self, templates_dir: str = "templates"):
        self.templates_dir = Path(templates_dir)
        self.templates_dir.mkdir(exist_ok=True)
        self._cache = {}
        logger.info(f"📚 Template manager initialized: {self.templates_dir}")
    
    def detect_form_type(self, pdf_bytes: bytes) -> Optional[str]:
        """
        Detect what type of form this is.
        Uses form signatures, text patterns, etc.
        
        Returns:
            form_id (e.g., "i-130") or None
        """
        try:
            import fitz
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            
            # Get first page text
            page = doc[0]
            text = page.get_text().lower()
            doc.close()
            
            # Check for common form identifiers
            signatures = {
                'i-130': ['petition for alien relative', 'uscis', 'form i-130'],
                'i-485': ['application to register', 'permanent residence', 'form i-485'],
                'i-765': ['application for employment', 'authorization', 'form i-765'],
                'i-864': ['affidavit of support', 'form i-864'],
                'n-400': ['application for naturalization', 'form n-400'],
                'i-140': ['immigrant petition', 'alien worker', 'form i-140'],
            }
            
            for form_id, patterns in signatures.items():
                if all(pattern in text for pattern in patterns[:2]):  # Match first 2 patterns
                    logger.info(f"   ✅ Detected form: {form_id.upper()}")
                    return form_id
            
            logger.info("   ℹ️  Form type not recognized")
            return None
            
        except Exception as e:
            logger.error(f"   ❌ Error detecting form type: {e}")
            return None
    
    def has_template(self, form_id: str) -> bool:
        """Check if we have a template for this form."""
        template_path = self.templates_dir / f"{form_id}.json"
        return template_path.exists()
    
    def load_template(self, form_id: str) -> Optional[FormTemplate]:
        """Load a template from disk."""
        # Check cache first
        if form_id in self._cache:
            return self._cache[form_id]
        
        template_path = self.templates_dir / f"{form_id}.json"
        
        if not template_path.exists():
            logger.warning(f"   ⚠️  No template found for: {form_id}")
            return None
        
        try:
            with open(template_path, 'r') as f:
                data = json.load(f)
            
            template = FormTemplate.from_dict(data)
            self._cache[form_id] = template
            
            logger.info(f"   ✅ Loaded template: {form_id} ({template.total_fields} fields)")
            return template
            
        except Exception as e:
            logger.error(f"   ❌ Error loading template {form_id}: {e}")
            return None
    
    def save_template(self, template: FormTemplate) -> bool:
        """Save a template to disk."""
        try:
            template_path = self.templates_dir / f"{template.form_id}.json"
            
            with open(template_path, 'w') as f:
                json.dump(template.to_dict(), f, indent=2)
            
            # Update cache
            self._cache[template.form_id] = template
            
            logger.info(f"   ✅ Saved template: {template.form_id}")
            return True
            
        except Exception as e:
            logger.error(f"   ❌ Error saving template: {e}")
            return False
    
    def apply_template(
        self,
        template: FormTemplate,
        profile_data: Dict[str, str]
    ) -> Dict[str, str]:
        """
        Apply a template to profile data.
        Returns mapping of acroform_name → fill_value
        """
        results = {}
        
        for acroform_name, profile_field in template.field_mappings.items():
            # Try to get value from profile
            value = self._get_profile_value(profile_field, profile_data)
            if value:
                results[acroform_name] = value
        
        logger.info(f"   📋 Template applied: {len(results)}/{template.total_fields} fields filled")
        return results
    
    def _get_profile_value(
        self,
        profile_field: str,
        profile_data: Dict[str, str]
    ) -> Optional[str]:
        """Get value from profile with fallbacks."""
        # Try exact match
        if profile_field in profile_data:
            return profile_data[profile_field]
        
        # Try without prefix
        if '.' in profile_field:
            short = profile_field.split('.', 1)[1]
            if short in profile_data:
                return profile_data[short]
            
            # Try with common prefixes
            for prefix in ['applicant', 'beneficiary', 'petitioner']:
                alt = f"{prefix}.{short}"
                if alt in profile_data:
                    return profile_data[alt]
        
        return None
    
    def list_templates(self) -> List[str]:
        """List all available templates."""
        templates = []
        for path in self.templates_dir.glob("*.json"):
            templates.append(path.stem)
        return sorted(templates)
    
    def create_template_from_sample(
        self,
        form_id: str,
        form_name: str,
        version: str,
        field_mappings: Dict[str, str],
        metadata: Optional[Dict] = None
    ) -> FormTemplate:
        """
        Create a new template.
        This would typically be called after analyzing a filled sample.
        """
        template = FormTemplate(
            form_id=form_id,
            form_name=form_name,
            version=version,
            total_fields=len(field_mappings),
            field_mappings=field_mappings,
            metadata=metadata or {}
        )
        
        self.save_template(template)
        return template


# Global instance
template_manager = TemplateManager()

