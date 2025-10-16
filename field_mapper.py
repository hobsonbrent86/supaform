"""
Intelligent Field Mapper Service
Maps detected form fields to canonical field names using multiple strategies.
"""
import os
import re
import logging
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass
from openai import OpenAI
from database import db
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Initialize OpenAI client
openai_client = None
try:
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        openai_client = OpenAI(api_key=api_key)
        logger.info("✅ OpenAI client initialized for field mapping")
    else:
        logger.warning("⚠️  OPENAI_API_KEY not found - AI field mapping will be unavailable")
except Exception as e:
    logger.error(f"❌ Failed to initialize OpenAI client: {e}")


@dataclass
class FieldMapping:
    """Represents a field mapping result"""
    detected_label: str
    canonical_name: str
    display_name: str
    category: str
    field_type: str
    confidence: float
    method: str  # "exact", "alias", "fuzzy", "openai", "new"
    field_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "detected_label": self.detected_label,
            "canonical_name": self.canonical_name,
            "display_name": self.display_name,
            "category": self.category,
            "field_type": self.field_type,
            "confidence": self.confidence,
            "method": self.method,
            "field_id": self.field_id
        }


class FieldMapperService:
    """
    Service for mapping detected form fields to canonical field names.
    Uses multiple strategies: exact match, alias lookup, fuzzy matching, and OpenAI.
    """
    
    def __init__(self):
        self._fields_cache: Optional[List[Dict[str, Any]]] = None
        self._cache_loaded = False
    
    async def _load_fields_cache(self, force_reload: bool = False) -> List[Dict[str, Any]]:
        """
        Load all active fields from database into cache.
        
        Args:
            force_reload: Force reload from database even if cached
            
        Returns:
            List of field dictionaries
        """
        if not self._cache_loaded or force_reload or self._fields_cache is None:
            try:
                logger.info("🔄 Loading fields from database...")
                result = db.client.table("fields").select("*").eq("is_active", True).execute()
                self._fields_cache = result.data if result.data else []
                self._cache_loaded = True
                logger.info(f"✅ Loaded {len(self._fields_cache)} active fields into cache")
            except Exception as e:
                logger.error(f"❌ Error loading fields: {e}")
                self._fields_cache = []
        
        return self._fields_cache
    
    def _normalize_label(self, label: str) -> str:
        """
        Normalize a field label for comparison.
        
        Args:
            label: Raw field label
            
        Returns:
            Normalized label (lowercase, trimmed, no extra spaces)
        """
        if not label:
            return ""
        
        # Convert to lowercase
        normalized = label.lower().strip()
        
        # Remove multiple spaces
        normalized = re.sub(r'\s+', ' ', normalized)
        
        # Remove common punctuation at start/end
        normalized = normalized.strip(':/|-_.')
        
        return normalized
    
    async def _try_exact_match(
        self,
        normalized_label: str,
        fields: List[Dict[str, Any]]
    ) -> Optional[FieldMapping]:
        """
        Try to find an exact match with a canonical name.
        
        Args:
            normalized_label: Normalized field label
            fields: List of field records from database
            
        Returns:
            FieldMapping if match found, None otherwise
        """
        for field in fields:
            # Check if normalized label matches canonical name (after removing category prefix)
            canonical_parts = field["canonical_name"].split(".", 1)
            if len(canonical_parts) == 2:
                field_name = canonical_parts[1].replace("_", " ")
                if normalized_label == field_name:
                    logger.info(f"   ✓ Exact match: '{normalized_label}' → {field['canonical_name']}")
                    return FieldMapping(
                        detected_label=normalized_label,
                        canonical_name=field["canonical_name"],
                        display_name=field["display_name"],
                        category=field["category"],
                        field_type=field["field_type"],
                        confidence=1.0,
                        method="exact",
                        field_id=field["id"]
                    )
        
        return None
    
    async def _try_alias_match(
        self,
        normalized_label: str,
        fields: List[Dict[str, Any]]
    ) -> Optional[FieldMapping]:
        """
        Try to find a match in field aliases.
        
        Args:
            normalized_label: Normalized field label
            fields: List of field records from database
            
        Returns:
            FieldMapping if match found, None otherwise
        """
        for field in fields:
            aliases = field.get("aliases", [])
            if aliases and normalized_label in [alias.lower() for alias in aliases]:
                logger.info(f"   ✓ Alias match: '{normalized_label}' → {field['canonical_name']}")
                return FieldMapping(
                    detected_label=normalized_label,
                    canonical_name=field["canonical_name"],
                    display_name=field["display_name"],
                    category=field["category"],
                    field_type=field["field_type"],
                    confidence=0.95,
                    method="alias",
                    field_id=field["id"]
                )
        
        return None
    
    async def _try_fuzzy_match(
        self,
        normalized_label: str,
        fields: List[Dict[str, Any]],
        threshold: float = 0.85  # Increased from 0.7 to reduce false positives
    ) -> Optional[FieldMapping]:
        """
        Try fuzzy matching (substring, contains, etc).
        
        Args:
            normalized_label: Normalized field label
            fields: List of field records from database
            threshold: Minimum confidence threshold
            
        Returns:
            FieldMapping if match found, None otherwise
        """
        best_match = None
        best_confidence = 0.0
        
        for field in fields:
            # Check aliases for fuzzy matches
            aliases = field.get("aliases", [])
            for alias in aliases:
                alias_lower = alias.lower()
                
                # Check if either contains the other
                if normalized_label in alias_lower or alias_lower in normalized_label:
                    # Calculate confidence based on length similarity
                    len_ratio = min(len(normalized_label), len(alias_lower)) / max(len(normalized_label), len(alias_lower))
                    
                    # More strict: require at least 60% length match
                    if len_ratio < 0.6:
                        continue
                    
                    confidence = 0.7 + (0.3 * len_ratio)  # 0.7-1.0 range
                    
                    if confidence > best_confidence:
                        best_confidence = confidence
                        best_match = FieldMapping(
                            detected_label=normalized_label,
                            canonical_name=field["canonical_name"],
                            display_name=field["display_name"],
                            category=field["category"],
                            field_type=field["field_type"],
                            confidence=confidence,
                            method="fuzzy",
                            field_id=field["id"]
                        )
        
        if best_match and best_confidence >= threshold:
            logger.info(f"   ✓ Fuzzy match: '{normalized_label}' → {best_match.canonical_name} (confidence: {best_confidence:.2f})")
            return best_match
        
        return None
    
    async def _try_openai_match(
        self,
        detected_label: str,
        normalized_label: str,
        fields: List[Dict[str, Any]]
    ) -> Optional[FieldMapping]:
        """
        Use OpenAI to intelligently map field label to canonical field.
        
        Args:
            detected_label: Original detected label
            normalized_label: Normalized field label
            fields: List of field records from database
            
        Returns:
            FieldMapping if match found, None otherwise
        """
        if not openai_client:
            return None
        
        try:
            # Build context of available fields
            fields_context = []
            for field in fields[:50]:  # Limit to avoid token limits
                fields_context.append({
                    "canonical": field["canonical_name"],
                    "display": field["display_name"],
                    "category": field["category"],
                    "type": field["field_type"],
                    "aliases": field.get("aliases", [])[:5]  # First 5 aliases
                })
            
            prompt = f"""You are a form field mapping expert. Map a detected form field label to the most appropriate canonical field name.

Detected field label: "{detected_label}"

Available canonical fields:
{chr(10).join([f"- {f['canonical']} ({f['category']}) - {f['display']}" for f in fields_context])}

Instructions:
1. Choose the MOST APPROPRIATE canonical field that matches the detected label
2. Consider the category context (e.g., applicant vs spouse vs child)
3. If the detected label mentions a specific person (spouse, child), use that category
4. Otherwise, default to "applicant" category for personal information
5. Return ONLY the canonical field name (e.g., "applicant.first_name")
6. If NO appropriate match exists, return "NONE"

Canonical field name:"""

            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a precise field mapping expert. Return only the canonical field name or NONE."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=50
            )
            
            result = response.choices[0].message.content.strip()
            
            if result and result != "NONE":
                # Find the matched field
                for field in fields:
                    if field["canonical_name"] == result:
                        logger.info(f"   ✓ OpenAI match: '{detected_label}' → {result}")
                        return FieldMapping(
                            detected_label=normalized_label,
                            canonical_name=field["canonical_name"],
                            display_name=field["display_name"],
                            category=field["category"],
                            field_type=field["field_type"],
                            confidence=0.85,
                            method="openai",
                            field_id=field["id"]
                        )
            
            logger.info(f"   ✗ OpenAI found no match for: '{detected_label}'")
            
        except Exception as e:
            logger.error(f"   ❌ OpenAI mapping error: {e}")
        
        return None
    
    async def _suggest_new_field(
        self,
        detected_label: str,
        normalized_label: str
    ) -> Optional[FieldMapping]:
        """
        Use OpenAI to suggest a new canonical field for an unmapped label.
        
        Args:
            detected_label: Original detected label
            normalized_label: Normalized field label
            
        Returns:
            FieldMapping suggestion for new field
        """
        if not openai_client:
            return None
        
        try:
            prompt = f"""You are a form field categorization expert. Analyze this detected form field and suggest how to add it to our canonical field system.

Detected field label: "{detected_label}"

Provide a JSON response with:
1. "canonical_name": Suggested canonical name in format "category.field_name" (use snake_case)
2. "display_name": Human-readable display name
3. "category": Category (applicant, spouse, child, employment, emergency_contact, medical, education, documents, or other)
4. "field_type": Field type (text, date, phone, email, address, number, or boolean)
5. "description": Brief description

Example categories:
- applicant: Personal info about the main applicant
- spouse: Spouse information
- child: Child information  
- employment: Job/work related
- emergency_contact: Emergency contact information
- medical: Medical/health information
- education: Educational background
- documents: ID documents (passport, license, etc)

Example response:
{{"canonical_name": "applicant.passport_country", "display_name": "Passport Country", "category": "applicant", "field_type": "text", "description": "Country that issued passport"}}

JSON response:"""

            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a precise categorization expert. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=150
            )
            
            result = response.choices[0].message.content.strip()
            
            # Parse JSON response
            import json
            suggestion = json.loads(result)
            
            logger.info(f"   💡 New field suggestion: '{detected_label}' → {suggestion['canonical_name']}")
            
            return FieldMapping(
                detected_label=normalized_label,
                canonical_name=suggestion["canonical_name"],
                display_name=suggestion["display_name"],
                category=suggestion["category"],
                field_type=suggestion["field_type"],
                confidence=0.6,
                method="new",
                field_id=None  # Not yet in database
            )
            
        except Exception as e:
            logger.error(f"   ❌ New field suggestion error: {e}")
        
        return None
    
    async def map_field(
        self,
        detected_label: str,
        suggest_new: bool = True
    ) -> Optional[FieldMapping]:
        """
        Map a detected field label to a canonical field using multiple strategies.
        
        Strategies (in order):
        1. Exact match with canonical name
        2. Alias match
        3. Fuzzy match
        4. OpenAI intelligent match
        5. OpenAI new field suggestion (if suggest_new=True)
        
        Args:
            detected_label: The raw field label detected from a form
            suggest_new: Whether to suggest new fields if no match found
            
        Returns:
            FieldMapping object or None
        """
        if not detected_label:
            return None
        
        # Normalize the label
        normalized_label = self._normalize_label(detected_label)
        if not normalized_label:
            return None
        
        logger.info(f"🔍 Mapping field: '{detected_label}'")
        
        # Load fields from database
        fields = await self._load_fields_cache()
        if not fields:
            logger.warning("⚠️  No fields loaded from database")
            return None
        
        # Strategy 1: Exact match
        mapping = await self._try_exact_match(normalized_label, fields)
        if mapping:
            return mapping
        
        # Strategy 2: Alias match
        mapping = await self._try_alias_match(normalized_label, fields)
        if mapping:
            return mapping
        
        # Strategy 3: Fuzzy match
        mapping = await self._try_fuzzy_match(normalized_label, fields)
        if mapping:
            return mapping
        
        # Strategy 4: OpenAI intelligent match
        mapping = await self._try_openai_match(detected_label, normalized_label, fields)
        if mapping:
            return mapping
        
        # Strategy 5: Suggest new field
        if suggest_new:
            logger.info(f"   ℹ️  No match found - suggesting new field...")
            mapping = await self._suggest_new_field(detected_label, normalized_label)
            if mapping:
                return mapping
        
        logger.warning(f"   ⚠️  Could not map field: '{detected_label}'")
        return None
    
    async def map_fields_batch(
        self,
        detected_labels: List[str],
        suggest_new: bool = True
    ) -> List[Optional[FieldMapping]]:
        """
        Map multiple fields at once (more efficient).
        
        Args:
            detected_labels: List of detected field labels
            suggest_new: Whether to suggest new fields
            
        Returns:
            List of FieldMapping objects (same order as input, None for unmapped)
        """
        logger.info(f"📋 Batch mapping {len(detected_labels)} fields...")
        
        results = []
        for label in detected_labels:
            mapping = await self.map_field(label, suggest_new=suggest_new)
            results.append(mapping)
        
        mapped_count = sum(1 for m in results if m is not None)
        logger.info(f"✅ Mapped {mapped_count}/{len(detected_labels)} fields")
        
        return results
    
    async def add_field(
        self,
        canonical_name: str,
        display_name: str,
        category: str,
        field_type: str,
        aliases: List[str],
        description: Optional[str] = None,
        confidence: float = 1.0
    ) -> Dict[str, Any]:
        """
        Add a new field to the database.
        
        Args:
            canonical_name: Canonical name (e.g., "applicant.passport_country")
            display_name: Human-readable name
            category: Category name
            field_type: Field type
            aliases: List of aliases
            description: Optional description
            confidence: Confidence score (0-1)
            
        Returns:
            Created field record
        """
        try:
            data = {
                "canonical_name": canonical_name,
                "display_name": display_name,
                "category": category,
                "field_type": field_type,
                "aliases": aliases,
                "description": description,
                "confidence": confidence,
                "is_active": True,
                "usage_count": 0
            }
            
            result = db.client.table("fields").insert(data).execute()
            
            # Reload cache
            await self._load_fields_cache(force_reload=True)
            
            logger.info(f"✅ Added new field: {canonical_name}")
            return result.data[0] if result.data else None
            
        except Exception as e:
            logger.error(f"❌ Error adding field: {e}")
            raise
    
    async def add_alias_to_field(
        self,
        field_id: str,
        new_alias: str
    ) -> bool:
        """
        Add a new alias to an existing field.
        
        Args:
            field_id: UUID of the field
            new_alias: New alias to add
            
        Returns:
            True if successful
        """
        try:
            # Get current field
            result = db.client.table("fields").select("*").eq("id", field_id).execute()
            if not result.data:
                logger.error(f"Field not found: {field_id}")
                return False
            
            field = result.data[0]
            aliases = field.get("aliases", [])
            
            # Add new alias if not already present
            normalized_alias = self._normalize_label(new_alias)
            if normalized_alias and normalized_alias not in [a.lower() for a in aliases]:
                aliases.append(new_alias)
                
                # Update field
                db.client.table("fields").update({"aliases": aliases}).eq("id", field_id).execute()
                
                # Reload cache
                await self._load_fields_cache(force_reload=True)
                
                logger.info(f"✅ Added alias '{new_alias}' to field {field['canonical_name']}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Error adding alias: {e}")
            return False
    
    async def track_discovery(
        self,
        detected_label: str,
        mapping: Optional[FieldMapping],
        form_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> None:
        """
        Track a field discovery in the database.
        
        Args:
            detected_label: The label detected from the form
            mapping: The mapping result (or None if unmapped)
            form_id: Optional UUID of the form
            user_id: Optional UUID of the user
        """
        try:
            data = {
                "detected_label": detected_label,
                "mapped_field_id": mapping.field_id if mapping else None,
                "form_id": form_id,
                "user_id": user_id,
                "mapping_confidence": mapping.confidence if mapping else None,
                "mapping_method": mapping.method if mapping else "none",
                "is_verified": False
            }
            
            db.client.table("field_discoveries").insert(data).execute()
            
            # If mapped, increment usage count
            if mapping and mapping.field_id:
                db.client.rpc("increment_field_usage", {"field_id": mapping.field_id}).execute()
            
        except Exception as e:
            logger.error(f"⚠️  Error tracking discovery (non-critical): {e}")
    
    def is_available(self) -> bool:
        """Check if field mapper is available"""
        return True  # Basic mapping always available; OpenAI is optional


# Global field mapper instance
field_mapper = FieldMapperService()

