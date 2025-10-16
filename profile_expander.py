"""
Automatic profile field expansion.
Detects new field types from forms and suggests adding them to the user's profile.
"""
from typing import List, Dict, Set, Optional
import logging

logger = logging.getLogger(__name__)

class ProfileExpander:
    """Manages automatic expansion of user profile fields based on detected form fields."""
    
    def __init__(self):
        # Common field categories for organization
        self.field_categories = {
            'personal': ['name', 'birth', 'age', 'gender', 'marital', 'ssn', 'alien'],
            'contact': ['phone', 'email', 'fax', 'mobile', 'cell'],
            'address': ['street', 'address', 'city', 'state', 'zip', 'postal', 'country', 'province'],
            'employment': ['employer', 'company', 'job', 'title', 'occupation', 'salary', 'income'],
            'education': ['school', 'university', 'degree', 'education', 'graduation'],
            'emergency': ['emergency', 'contact'],
            'medical': ['health', 'insurance', 'medical', 'doctor', 'allergy'],
            'legal': ['license', 'passport', 'citizenship', 'visa', 'immigration'],
            'family': ['spouse', 'children', 'parent', 'sibling', 'relative'],
        }
    
    def categorize_field(self, field_label: str) -> str:
        """
        Determine which category a field belongs to.
        
        Args:
            field_label: The detected field label
            
        Returns:
            Category name
        """
        label_lower = field_label.lower()
        
        for category, keywords in self.field_categories.items():
            if any(keyword in label_lower for keyword in keywords):
                return category
        
        return 'other'
    
    def normalize_field_name(self, field_label: str) -> str:
        """
        Convert a field label to a standardized field name.
        
        Args:
            field_label: Raw field label from form
            
        Returns:
            Normalized field name (snake_case)
        """
        import re
        
        # Remove special characters and extra spaces
        cleaned = re.sub(r'[^\w\s]', '', field_label)
        cleaned = ' '.join(cleaned.split())
        
        # Convert to snake_case
        snake_case = cleaned.lower().replace(' ', '_')
        
        # Truncate if too long
        if len(snake_case) > 50:
            snake_case = snake_case[:50]
        
        return snake_case
    
    def suggest_new_fields(
        self,
        detected_labels: List[str],
        existing_profile_fields: Set[str],
        unmatched_labels: List[str]
    ) -> List[Dict[str, str]]:
        """
        Suggest new profile fields based on unmatched detected fields.
        
        Args:
            detected_labels: All field labels detected from form
            existing_profile_fields: Fields already in user's profile
            unmatched_labels: Labels that didn't match any profile field
            
        Returns:
            List of suggested new fields with metadata
        """
        suggestions = []
        
        # Filter unmatched labels to only meaningful fields
        meaningful_unmatched = []
        skip_terms = [
            'field_', 'unlabeled', 'box', 'check', 'select', 'yes', 'no',
            'instructions', 'please', 'see', 'above', 'below', 'page',
            'form', 'section', 'part', 'preparer', 'item', 'provided', 'sheet'
        ]
        
        for label in unmatched_labels:
            label_lower = label.lower()
            # Skip generic/administrative labels
            if any(skip in label_lower for skip in skip_terms):
                continue
            # Skip very short labels
            if len(label.strip()) < 3:
                continue
            # Skip if too long (probably not a field label)
            if len(label) > 100:
                continue
            
            meaningful_unmatched.append(label)
        
        # Create suggestions
        for label in meaningful_unmatched:
            field_name = self.normalize_field_name(label)
            
            # Skip if we already have this field
            if field_name in existing_profile_fields:
                continue
            
            category = self.categorize_field(label)
            
            suggestions.append({
                'original_label': label,
                'field_name': field_name,
                'category': category,
                'display_name': label.title(),
            })
        
        # Deduplicate suggestions
        seen_names = set()
        unique_suggestions = []
        for suggestion in suggestions:
            if suggestion['field_name'] not in seen_names:
                seen_names.add(suggestion['field_name'])
                unique_suggestions.append(suggestion)
        
        logger.info(f"💡 Suggested {len(unique_suggestions)} new profile fields")
        return unique_suggestions
    
    def auto_add_fields_to_profile(
        self,
        suggestions: List[Dict[str, str]],
        user_id: str,
        auth_token: str,
        max_auto_add: int = 10
    ) -> int:
        """
        Automatically add suggested fields to user's profile (with empty values).
        
        Args:
            suggestions: List of suggested fields
            user_id: User ID
            auth_token: Authentication token
            max_auto_add: Maximum number of fields to add automatically
            
        Returns:
            Number of fields added
        """
        from database import db
        
        added_count = 0
        
        # Limit how many we auto-add to avoid profile bloat
        suggestions_to_add = suggestions[:max_auto_add]
        
        for suggestion in suggestions_to_add:
            try:
                # Add field with empty value (user can fill later)
                result = db.upsert_user_info(
                    user_id=user_id,
                    field_name=suggestion['field_name'],
                    field_value='',  # Empty - user fills later
                    category=suggestion['category'],
                    auth_token=auth_token
                )
                
                if result:
                    added_count += 1
                    logger.info(f"   ✅ Added new profile field: {suggestion['field_name']} ({suggestion['category']})")
            
            except Exception as e:
                logger.error(f"   ❌ Failed to add field {suggestion['field_name']}: {e}")
        
        return added_count


# Global instance
profile_expander = ProfileExpander()


