"""
Smart field matcher that uses context and patterns to match unlabeled fields.
"""
from typing import List, Dict, Optional
from dataclasses import dataclass

@dataclass
class FieldContext:
    """Context about a field's position and nearby fields."""
    label: str
    page: int
    index: int  # Position on page
    nearby_fields: List[str]  # Labels of nearby fields

def infer_unlabeled_field(field_label: str, context: FieldContext, profile_fields: List[str]) -> Optional[str]:
    """
    Infer what an unlabeled field (field_N) might be based on context.
    
    Args:
        field_label: The field label (e.g., "field_42")
        context: Context about surrounding fields
        profile_fields: Available profile fields
        
    Returns:
        Inferred profile field name or None
    """
    if not field_label.startswith('field_'):
        return None
    
    # Look at nearby fields to infer context
    nearby = [f.lower() for f in context.nearby_fields]
    
    # Pattern 1: After "First Name" usually comes "Middle Name" or "Last Name"
    if any('first name' in n or 'given name' in n for n in nearby):
        if any('last name' in n or 'family name' in n for n in nearby):
            # Between first and last = middle
            if 'middle_name' in profile_fields:
                return 'middle_name'
        else:
            # After first name without last = probably last name
            if 'last_name' in profile_fields:
                return 'last_name'
    
    # Pattern 2: After "Last Name" often comes "First Name"
    if any('last name' in n or 'family name' in n for n in nearby):
        if 'first_name' in profile_fields:
            return 'first_name'
    
    # Pattern 3: After "Street Address" comes "City", "State", "ZIP"
    if any('address' in n or 'street' in n for n in nearby):
        if any('city' in n for n in nearby):
            if 'state' in profile_fields:
                return 'state'
        elif any('state' in n for n in nearby):
            if 'zip_code' in profile_fields:
                return 'zip_code'
        else:
            if 'city' in profile_fields:
                return 'city'
    
    # Pattern 4: After "City" comes "State" then "ZIP"
    if any('city' in n for n in nearby):
        if any('zip' in n or 'postal' in n for n in nearby):
            if 'state' in profile_fields:
                return 'state'
        else:
            if 'state' in profile_fields:
                return 'state'
    
    # Pattern 5: After "Date of Birth" might be "Place of Birth" or "Age"
    if any('date' in n or 'born' in n or 'birth' in n for n in nearby):
        if 'date_of_birth' in profile_fields:
            return 'date_of_birth'
    
    # Pattern 6: After "Phone" might be another phone field
    if any('phone' in n or 'number' in n for n in nearby):
        if 'phone_mobile' in profile_fields:
            return 'phone_mobile'
    
    # Pattern 7: After "Email" might be confirm email or alternate email
    if any('email' in n for n in nearby):
        if 'email' in profile_fields:
            return 'email'
    
    # Pattern 8: If no specific pattern, make educated guesses based on position
    # Rotate through common fields to maximize coverage
    field_rotation = [
        'first_name', 'middle_name', 'last_name', 'street_address_1', 
        'street_address_2', 'city', 'state', 'zip_code', 'country',
        'date_of_birth', 'phone_mobile', 'email', 'nationality'
    ]
    
    # Use index to rotate through fields - expanded to cover more
    rotation_index = context.index % len(field_rotation)
    candidate = field_rotation[rotation_index]
    if candidate in profile_fields:
        return candidate
    
    # Pattern 9: Look for number patterns - usually phone, zip, or ssn
    if any('number' in n or 'phone' in n for n in nearby):
        if 'phone_mobile' in profile_fields:
            return 'phone_mobile'
    
    # Pattern 10: Look for geographic patterns
    if any('city' in n or 'state' in n or 'country' in n for n in nearby):
        if 'country' in profile_fields:
            return 'country'
    
    return None

def get_field_context(all_fields: List, field_index: int, window: int = 3) -> FieldContext:
    """
    Get context for a field by looking at nearby fields.
    
    Args:
        all_fields: All detected fields
        field_index: Index of the field to get context for
        window: How many fields before/after to consider
        
    Returns:
        FieldContext object
    """
    field = all_fields[field_index]
    
    # Get nearby fields (within window)
    start = max(0, field_index - window)
    end = min(len(all_fields), field_index + window + 1)
    
    nearby_labels = []
    for i in range(start, end):
        if i != field_index and all_fields[i].label:
            nearby_labels.append(all_fields[i].label)
    
    return FieldContext(
        label=field.label or f"field_{field_index}",
        page=1,  # Would need to track this
        index=field_index,
        nearby_fields=nearby_labels
    )

