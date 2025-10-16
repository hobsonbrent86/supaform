#!/usr/bin/env python3
"""
AcroForm Field Name Parser
Intelligently parses PDF AcroForm field names and maps them to profile data.

Field names like "form1[0].#subform[0].Pt2Line4a_FamilyName[0]" need to be
parsed to extract the semantic meaning: "FamilyName" = last_name
"""

import re
import logging
from typing import Dict, Optional, List, Tuple

logger = logging.getLogger(__name__)

class AcroFormFieldParser:
    """
    Parses AcroForm field names and maps them intelligently to profile fields.
    """
    
    def __init__(self):
        # Mapping of common field name patterns to profile fields
        self.field_patterns = {
            # Name fields
            r'family.*name|lastname|surname': 'applicant.last_name',
            r'given.*name|firstname|fname': 'applicant.first_name',
            r'middle.*name|middlename|mname': 'applicant.middle_name',
            r'maiden.*name': 'applicant.maiden_name',
            
            # Contact
            r'email': 'applicant.email',
            r'phone|telephone': 'applicant.phone_mobile',
            r'daytime.*phone': 'applicant.phone_work',
            r'mobile': 'applicant.phone_mobile',
            
            # Address
            r'street|address.*line.*1|addr1': 'applicant.street_address_1',
            r'address.*line.*2|addr2|apt|apartment|suite': 'applicant.street_address_2',
            r'city|town': 'applicant.city',
            r'state|province': 'applicant.state',
            r'zip|postal': 'applicant.zip_code',
            r'country': 'applicant.country',
            
            # Personal info
            r'ssn|social.*security': 'applicant.ssn',
            r'dob|date.*of.*birth|birthdate': 'applicant.date_of_birth',
            r'gender|sex': 'applicant.gender',
            r'alien.*number|a.*number|uscis.*number': 'applicant.alien_number',
            r'nationality|citizenship': 'applicant.nationality',
            
            # Immigration specific
            r'country.*of.*birth|birth.*country': 'applicant.country_of_birth',
            r'place.*of.*birth|birth.*place': 'applicant.city_of_birth',
            r'passport.*number': 'applicant.passport_number',
            r'port.*of.*entry': 'applicant.port_of_entry',
            r'visa.*number': 'applicant.visa_number',
            
            # Relationship (for i-130 specific)
            r'spouse': 'relationship.spouse',
            r'parent': 'relationship.parent',
            r'child': 'relationship.child',
            r'sibling': 'relationship.sibling',
            
            # Other
            r'occupation|job.*title': 'applicant.job_title',
            r'employer|company': 'applicant.company_name',
            
            # Physical attributes
            r'eye.*color': 'applicant.eye_color',
            r'hair.*color': 'applicant.hair_color',
            r'height.*feet|ft': 'applicant.height_feet',
            r'height.*inches|in': 'applicant.height_inches',
            r'weight': 'applicant.weight',
            
            # Gender/Sex checkboxes
            r'^male$': 'applicant.gender',
            r'^female$': 'applicant.gender',
            
            # Marital status checkboxes
            r'divorced': 'applicant.marital_status',
            r'annulled': 'applicant.marital_status',
            r'widowed': 'applicant.marital_status',
            r'separated': 'applicant.marital_status',
            r'in.*wedlock|inwedlock': 'relationship.in_wedlock',
            
            # Race/Ethnicity checkboxes
            r'asian': 'applicant.ethnicity',
            r'black|african': 'applicant.ethnicity',
            r'white|caucasian': 'applicant.ethnicity',
            r'american.*indian|alaska.*native': 'applicant.ethnicity',
            r'native.*hawaiian|pacific.*islander': 'applicant.ethnicity',
            
            # Date fields (specific types)
            r'date.*marriage|marriage.*date': 'relationship.date_of_marriage',
            r'date.*employment.*began|employment.*start': 'applicant.employment_start_date',
            r'date.*from|from.*date': 'applicant.date_from',
            r'date.*to|to.*date|until.*date': 'applicant.date_to',
            r'date.*arrival|arrival.*date': 'applicant.date_of_arrival',
            r'date.*admission|admission.*date': 'applicant.date_of_admission',
            r'date.*issuance|issued.*date': 'applicant.date_of_issuance',
            r'expir.*date|date.*expir': 'applicant.expiration_date',
            r'date.*marriage.*ended': 'relationship.date_marriage_ended',
            r'date.*filed': 'applicant.date_filed',
            r'date.*signature|signature.*date': 'applicant.date_of_signature',
            
            # Immigration-specific detailed fields
            r'class.*admission': 'applicant.class_of_admission',
            r'arrival.*departure|i-94': 'applicant.i94_number',
            r'port.*entry': 'applicant.port_of_entry',
            r'manner.*entry': 'applicant.manner_of_entry',
            r'status.*expir': 'applicant.status_expiration',
            
            # Form metadata and misc
            r'additional.*info|remarks': 'applicant.additional_info',
            r'page.*number': 'form.page_number',
            r'part.*number': 'form.part_number',
            
            # Interpreter/Preparer
            r'interpreter.*business|interpreter.*org': 'interpreter.organization',
            r'preparer.*business': 'preparer.business_name',
            
            # Generic yes/no checkboxes
            r'^yes$': 'form.checkbox_yes',
            r'^no$': 'form.checkbox_no',
            r'^checkbox$': 'form.checkbox',
            
            # Marital status detailed
            r'^married$': 'applicant.marital_status',
            r'number.*marriages': 'applicant.number_of_marriages',
            r'marital.*status': 'applicant.marital_status',
            
            # Language
            r'language': 'applicant.language',
            r'name.*language': 'applicant.language',
            
            # Immigration legal terms
            r'exclusion': 'applicant.exclusion_history',
            r'removal': 'applicant.removal_history',
            r'rescission': 'applicant.rescission_history',
            r'result': 'applicant.result',
            
            # Relationship details
            r'^relationship$': 'relationship.type',
            r'out.*of.*wedlock': 'relationship.out_of_wedlock',
            
            # Place/Location
            r'place.*issuance': 'applicant.place_of_issuance',
            r'exp.*date': 'applicant.expiration_date',
            
            # Citizenship
            r'us.*citizen|uscitizen': 'applicant.us_citizen',
            r'lpr|lawful.*permanent': 'applicant.lpr_status',
            
            # Address unit types
            r'^unit$|unit.*type': 'applicant.unit_type',
            
            # Representative
            r'representative.*name': 'representative.name',
            
            # Item numbering (form metadata)
            r'item.*number': 'form.item_number',
            
            # Weight measurements
            r'pound': 'applicant.weight',
            
            # Signature (mark as non-fillable)
            r'signature': 'form.signature',
        }
        
    def extract_semantic_name(self, acroform_name: str) -> str:
        """
        Extract the semantic field name from an AcroForm field name.
        
        Examples:
            "form1[0].#subform[0].Pt2Line4a_FamilyName[0]" → "FamilyName"
            "Pt2Line11_SSN[0]" → "SSN"
            "Pt1Line1_Spouse[0]" → "Spouse"
        """
        # Remove array indices
        name = re.sub(r'\[\d+\]', '', acroform_name)
        
        # Remove form/subform prefixes
        name = re.sub(r'^form\d+\.#?subform\d+\.', '', name)
        
        # Extract the last meaningful part (usually after underscore)
        parts = name.split('_')
        if len(parts) > 1:
            # Take the part after the last underscore
            semantic = parts[-1]
        else:
            # No underscore, use the whole name
            semantic = name
        
        # Remove common prefixes like Pt, Line, etc
        semantic = re.sub(r'^(Pt|Part|Line|Section)\d+[a-z]?', '', semantic)
        
        return semantic.strip('._-')
    
    def match_to_profile(self, acroform_name: str) -> Optional[str]:
        """
        Match an AcroForm field name to a profile field.
        
        Args:
            acroform_name: The AcroForm field name (e.g., "Pt2Line4a_FamilyName[0]")
            
        Returns:
            Canonical profile field name (e.g., "applicant.last_name") or None
        """
        # Extract semantic name
        semantic = self.extract_semantic_name(acroform_name)
        
        # Convert to lowercase for pattern matching
        semantic_lower = semantic.lower()
        
        logger.debug(f"   Matching '{acroform_name}' → semantic: '{semantic}'")
        
        # Try pattern matching
        for pattern, profile_field in self.field_patterns.items():
            if re.search(pattern, semantic_lower):
                logger.info(f"   ✓ Matched '{semantic}' → {profile_field} (pattern: {pattern})")
                return profile_field
        
        logger.debug(f"   ✗ No match for '{semantic}'")
        return None
    
    def parse_all_fields(self, acroform_fields: List[str]) -> Dict[str, str]:
        """
        Parse a list of AcroForm field names and return a mapping.
        
        Args:
            acroform_fields: List of AcroForm field names
            
        Returns:
            Dict mapping AcroForm names to profile field names
        """
        mapping = {}
        matched = 0
        
        for field_name in acroform_fields:
            profile_field = self.match_to_profile(field_name)
            if profile_field:
                mapping[field_name] = profile_field
                matched += 1
        
        logger.info(f"📊 Mapped {matched}/{len(acroform_fields)} AcroForm fields ({matched/len(acroform_fields)*100:.1f}%)")
        
        return mapping
    
    def get_fill_value(self, acroform_name: str, profile_data: Dict[str, str]) -> Optional[str]:
        """
        Get the fill value for an AcroForm field from profile data.
        
        Args:
            acroform_name: The AcroForm field name
            profile_data: Profile data dictionary (canonical_name: value)
            
        Returns:
            Value to fill, or None
        """
        profile_field = self.match_to_profile(acroform_name)
        
        if not profile_field:
            return None
        
        # Try exact match first
        if profile_field in profile_data:
            return profile_data[profile_field]
        
        # Try without category prefix
        # e.g., if we have "first_name" but need "applicant.first_name"
        field_short = profile_field.split('.', 1)[-1]
        if field_short in profile_data:
            return profile_data[field_short]
        
        # Try with different category prefixes
        for prefix in ['applicant', 'spouse', 'child', 'petitioner', 'beneficiary']:
            alt_field = f"{prefix}.{field_short}"
            if alt_field in profile_data:
                return profile_data[alt_field]
        
        return None
    
    def analyze_form_structure(self, acroform_fields: List[str]) -> Dict[str, any]:
        """
        Analyze the structure of AcroForm fields to understand the form better.
        
        Returns statistics and patterns found in the form.
        """
        stats = {
            'total': len(acroform_fields),
            'parts': {},
            'field_types': {},
            'unmapped_semantics': set()
        }
        
        for field_name in acroform_fields:
            # Extract part number (like "Pt2" from "Pt2Line4a_FamilyName")
            part_match = re.search(r'Pt(\d+)', field_name)
            if part_match:
                part_num = int(part_match.group(1))
                stats['parts'][part_num] = stats['parts'].get(part_num, 0) + 1
            
            # Track unmapped fields
            semantic = self.extract_semantic_name(field_name)
            if not self.match_to_profile(field_name):
                stats['unmapped_semantics'].add(semantic)
        
        return stats


# Global instance
acroform_parser = AcroFormFieldParser()

