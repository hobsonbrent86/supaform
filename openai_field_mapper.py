"""
OpenAI-powered intelligent field mapping
Uses GPT to understand form field labels and map them to profile fields
"""
import os
import logging
from typing import Dict, List, Optional
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class OpenAIFieldMapper:
    """Uses OpenAI to intelligently map form fields to profile fields."""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("⚠️ OPENAI_API_KEY not found - OpenAI field mapping disabled")
            self.client = None
        else:
            self.client = OpenAI(api_key=api_key)
            logger.info("✅ OpenAI field mapper initialized")
    
    def is_available(self) -> bool:
        """Check if OpenAI is available."""
        return self.client is not None
    
    def map_field_label(self, detected_label: str, profile_fields: List[str]) -> Optional[str]:
        """
        Use OpenAI to map a detected field label to a profile field.
        
        Args:
            detected_label: The label detected from the form (e.g., "Applicant's First Name")
            profile_fields: List of available profile field names
            
        Returns:
            Best matching profile field name or None
        """
        if not self.is_available():
            return None
        
        try:
            prompt = f"""You are a form field mapping expert. 

Detected form field label: "{detected_label}"

Available profile fields:
{chr(10).join(f'- {field}' for field in profile_fields)}

Your task: Determine which profile field (if any) best matches the detected label.
Return ONLY the exact profile field name, or "NONE" if no good match exists.

Examples:
- "Applicant's First Name" → first_name
- "Home Phone" → phone_home  
- "Mailing Address Line 1" → street_address_1
- "DOB" → date_of_birth
- "Social Security #" → ssn
- "Random Field" → NONE

Response (field name only):"""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # Fast and cheap
                messages=[
                    {"role": "system", "content": "You are a precise field mapping assistant. Return only the field name or NONE."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0,  # Deterministic
                max_tokens=20
            )
            
            result = response.choices[0].message.content.strip()
            
            if result == "NONE" or result not in profile_fields:
                logger.info(f"   🤖 OpenAI: '{detected_label}' → No match")
                return None
            
            logger.info(f"   🤖 OpenAI: '{detected_label}' → {result}")
            return result
            
        except Exception as e:
            logger.error(f"   ❌ OpenAI mapping error: {e}")
            return None
    
    def map_multiple_fields(
        self, 
        detected_labels: List[str], 
        profile_fields: List[str]
    ) -> Dict[str, Optional[str]]:
        """
        Map multiple detected labels at once (more efficient).
        
        Args:
            detected_labels: List of labels detected from form
            profile_fields: List of available profile field names
            
        Returns:
            Dictionary mapping detected labels to profile fields
        """
        if not self.is_available():
            return {label: None for label in detected_labels}
        
        try:
            prompt = f"""You are a form field mapping expert.

Detected form field labels:
{chr(10).join(f'{i+1}. "{label}"' for i, label in enumerate(detected_labels))}

Available profile fields:
{chr(10).join(f'- {field}' for field in profile_fields)}

Your task: Map each detected label to the best matching profile field.
Return a JSON object with detected labels as keys and profile field names as values.
Use "NONE" if no good match exists.

Example response format:
{{
  "First Name": "first_name",
  "Home Phone": "phone_home",
  "Random Field": "NONE"
}}

Response (JSON only):"""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a precise field mapping assistant. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            
            # Convert NONE to None and validate
            mappings = {}
            for label in detected_labels:
                mapped = result.get(label, "NONE")
                if mapped == "NONE" or mapped not in profile_fields:
                    mappings[label] = None
                else:
                    mappings[label] = mapped
                    logger.info(f"   🤖 OpenAI: '{label}' → {mapped}")
            
            return mappings
            
        except Exception as e:
            logger.error(f"   ❌ OpenAI batch mapping error: {e}")
            return {label: None for label in detected_labels}
    
    def enhance_field_label(self, raw_text: str) -> str:
        """
        Use OpenAI to clean up and standardize a detected field label.
        
        Args:
            raw_text: Raw OCR text near a field
            
        Returns:
            Cleaned, standardized label
        """
        if not self.is_available():
            return raw_text
        
        try:
            prompt = f"""You are a form label cleaner. 

Raw OCR text: "{raw_text}"

Your task: Extract and clean the form field label. Remove:
- Section headers (CONTACT, INFORMATION, APPLICATION, etc.)
- OCR errors (replace numbers with letters)
- Extra punctuation and symbols
- Adjacent field names that got included

Examples:
- "F1rst Name:" → "First Name"
- "Ph0ne # (Home)" → "Phone Home"  
- "E-ma1l Address*" → "Email Address"
- "Phone Number CONTACT" → "Phone Number"
- "Street Address Phone" → "Street Address"
- "Email Postal Code" → "Postal Code"
- "Last Name INFORMATION" → "Last Name"
- "Work State /" → "State"

Return only the PRIMARY field label (no explanation):"""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a text cleaning assistant. Return only the cleaned text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0,
                max_tokens=30
            )
            
            cleaned = response.choices[0].message.content.strip()
            logger.info(f"   🤖 OpenAI cleaned: '{raw_text}' → '{cleaned}'")
            return cleaned
            
        except Exception as e:
            logger.error(f"   ❌ OpenAI cleaning error: {e}")
            return raw_text


# Global instance
openai_mapper = OpenAIFieldMapper()

