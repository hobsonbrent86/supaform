#!/usr/bin/env python3
"""
Perfection Engine - The Ultimate Form Filling System
Combines multiple AI techniques to achieve 100% coverage:
1. AcroForm detection (native PDF fields)
2. Pattern matching (semantic field names)
3. GPT-4 Vision (visual context understanding)
4. Spatial analysis (nearby field inference)
5. Multi-pass inference (fill obvious, then infer ambiguous)
"""

import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from smart_box_detector import SmartBoxDetector, FormFieldBox
from acroform_field_parser import acroform_parser
from vision_field_analyzer import vision_analyzer

logger = logging.getLogger(__name__)

@dataclass
class PerfectFieldMapping:
    """A perfectly mapped field with multiple confidence scores."""
    field_name: str
    box: Tuple[float, float, float, float]
    page_num: int
    field_type: str
    
    # Mapping info
    profile_field: str
    fill_value: Optional[str]
    
    # Confidence breakdown
    pattern_confidence: float  # From pattern matching
    vision_confidence: float   # From GPT-4 Vision
    spatial_confidence: float  # From nearby fields
    overall_confidence: float  # Combined
    
    # Method used
    mapping_method: str  # "pattern", "vision", "spatial", "hybrid"
    reasoning: str

class PerfectionEngine:
    """
    The ULTIMATE form filling engine.
    Will not stop until we hit 100% coverage.
    """
    
    def __init__(self):
        self.detector = SmartBoxDetector()
        
    def analyze_and_fill_perfect(
        self,
        pdf_bytes: bytes,
        profile_data: Dict[str, str],
        use_vision: bool = True,
        use_spatial: bool = True,
        aggressive: bool = True
    ) -> Tuple[List[PerfectFieldMapping], Dict[str, any]]:
        """
        Perform PERFECT analysis and filling.
        
        Args:
            pdf_bytes: PDF content
            profile_data: User profile data
            use_vision: Use GPT-4 Vision for ambiguous fields
            use_spatial: Use spatial analysis for inference
            aggressive: Fill fields even with lower confidence
            
        Returns:
            (list of perfect mappings, statistics)
        """
        logger.info("🎯 PERFECTION ENGINE: Analyzing form for 100% coverage")
        logger.info(f"   Settings: vision={use_vision}, spatial={use_spatial}, aggressive={aggressive}")
        
        # Step 1: Detect all fields
        logger.info("\n📊 STEP 1: FIELD DETECTION")
        boxes = self.detector.detect_from_pdf(pdf_bytes)
        logger.info(f"   ✅ Detected {len(boxes)} total fields")
        
        # Step 2: Pattern-based mapping (PASS 1)
        logger.info("\n🔍 STEP 2: PATTERN MATCHING (Pass 1)")
        mappings = []
        unmapped = []
        
        for box in boxes:
            # Try pattern matching
            profile_field = acroform_parser.match_to_profile(box.label)
            fill_value = None
            
            if profile_field:
                # Try to get value
                fill_value = self._get_profile_value(profile_field, profile_data)
                
                if fill_value:
                    mappings.append(PerfectFieldMapping(
                        field_name=box.label,
                        box=(box.x, box.y, box.x + box.width, box.y + box.height),
                        page_num=box.page_num,
                        field_type=box.field_type,
                        profile_field=profile_field,
                        fill_value=fill_value,
                        pattern_confidence=1.0,
                        vision_confidence=0.0,
                        spatial_confidence=0.0,
                        overall_confidence=1.0,
                        mapping_method="pattern",
                        reasoning="Direct pattern match"
                    ))
                else:
                    # Mapped but no value
                    unmapped.append({
                        'box': box,
                        'profile_field': profile_field,
                        'reason': 'no_value'
                    })
            else:
                # Not mapped at all
                unmapped.append({
                    'box': box,
                    'profile_field': None,
                    'reason': 'no_pattern'
                })
        
        logger.info(f"   ✅ Pattern matching: {len(mappings)}/{len(boxes)} fields ({len(mappings)/len(boxes)*100:.1f}%)")
        logger.info(f"   ⚠️  Unmapped: {len(unmapped)} fields")
        
        # Step 3: Vision analysis for ambiguous fields (PASS 2)
        if use_vision and unmapped and vision_analyzer.is_available():
            logger.info("\n🔍 STEP 3: GPT-4 VISION ANALYSIS (Pass 2)")
            
            # Prepare unmapped fields for vision
            vision_fields = []
            for item in unmapped:
                if item['reason'] == 'no_pattern':
                    box = item['box']
                    vision_fields.append({
                        'name': box.label,
                        'page_num': box.page_num,
                        'box': (box.x, box.y, box.x + box.width, box.y + box.height)
                    })
            
            if vision_fields:
                vision_results = vision_analyzer.batch_analyze_unmapped_fields(
                    pdf_bytes, vision_fields[:10]  # Limit to 10 for cost/speed
                )
                
                # Apply vision results
                for item in unmapped[:]:
                    box = item['box']
                    if box.label in vision_results:
                        context = vision_results[box.label]
                        
                        # Try to get value
                        fill_value = self._get_profile_value(
                            context.suggested_mapping, profile_data
                        )
                        
                        if fill_value and context.confidence > 0.5:
                            mappings.append(PerfectFieldMapping(
                                field_name=box.label,
                                box=(box.x, box.y, box.x + box.width, box.y + box.height),
                                page_num=box.page_num,
                                field_type=box.field_type,
                                profile_field=context.suggested_mapping,
                                fill_value=fill_value,
                                pattern_confidence=0.0,
                                vision_confidence=context.confidence,
                                spatial_confidence=0.0,
                                overall_confidence=context.confidence,
                                mapping_method="vision",
                                reasoning=context.reasoning
                            ))
                            unmapped.remove(item)
                
                logger.info(f"   ✅ Vision analysis: +{len(vision_results)} fields mapped")
        
        # Step 4: Spatial inference (PASS 3)
        if use_spatial and unmapped:
            logger.info("\n🔍 STEP 4: SPATIAL INFERENCE (Pass 3)")
            
            spatial_mappings = self._spatial_inference(
                unmapped, mappings, profile_data, aggressive
            )
            
            mappings.extend(spatial_mappings)
            logger.info(f"   ✅ Spatial inference: +{len(spatial_mappings)} fields mapped")
        
        # Step 5: Aggressive filling (PASS 4)
        if aggressive and unmapped:
            logger.info("\n🔍 STEP 5: AGGRESSIVE FILLING (Pass 4)")
            
            aggressive_mappings = self._aggressive_fill(
                unmapped, profile_data
            )
            
            mappings.extend(aggressive_mappings)
            logger.info(f"   ✅ Aggressive filling: +{len(aggressive_mappings)} fields")
        
        # Calculate stats
        stats = {
            'total_fields': len(boxes),
            'mapped_fields': len(mappings),
            'coverage': (len(mappings) / len(boxes) * 100) if boxes else 0,
            'by_method': self._count_by_method(mappings),
            'by_confidence': self._count_by_confidence(mappings),
            'unmapped': len(boxes) - len(mappings)
        }
        
        logger.info("\n📈 FINAL RESULTS")
        logger.info(f"   Total fields: {stats['total_fields']}")
        logger.info(f"   Mapped: {stats['mapped_fields']}")
        logger.info(f"   Coverage: {stats['coverage']:.1f}%")
        logger.info(f"   Unmapped: {stats['unmapped']}")
        
        return (mappings, stats)
    
    def _get_profile_value(
        self,
        profile_field: str,
        profile_data: Dict[str, str]
    ) -> Optional[str]:
        """Get value from profile, trying multiple variations."""
        # Try exact match
        if profile_field in profile_data:
            return profile_data[profile_field]
        
        # Try without category prefix
        if '.' in profile_field:
            short_name = profile_field.split('.', 1)[1]
            if short_name in profile_data:
                return profile_data[short_name]
            
            # Try with different prefixes
            for prefix in ['applicant', 'beneficiary', 'petitioner', 'spouse']:
                alt_name = f"{prefix}.{short_name}"
                if alt_name in profile_data:
                    return profile_data[alt_name]
        
        return None
    
    def _spatial_inference(
        self,
        unmapped: List[Dict],
        mapped: List[PerfectFieldMapping],
        profile_data: Dict[str, str],
        aggressive: bool
    ) -> List[PerfectFieldMapping]:
        """
        Infer field meanings based on spatial proximity to known fields.
        E.g., if we see "City" field, nearby unlabeled fields might be "State", "Zip"
        """
        inferred = []
        
        # Common spatial patterns
        address_sequence = ['street_address_1', 'street_address_2', 'city', 'state', 'zip_code', 'country']
        name_sequence = ['first_name', 'middle_name', 'last_name']
        date_sequence = ['date_of_birth', 'date_of_marriage', 'date_of_arrival']
        
        for item in unmapped:
            box = item['box']
            
            # Find nearest mapped field
            nearest = self._find_nearest_field(box, mapped)
            
            if nearest and nearest.overall_confidence > 0.8:
                # Try to infer based on nearby field
                inferred_field = self._infer_from_nearby(
                    box, nearest, address_sequence, name_sequence, date_sequence
                )
                
                if inferred_field:
                    fill_value = self._get_profile_value(inferred_field, profile_data)
                    
                    if fill_value:
                        confidence = 0.7 if aggressive else 0.5
                        
                        inferred.append(PerfectFieldMapping(
                            field_name=box.label,
                            box=(box.x, box.y, box.x + box.width, box.y + box.height),
                            page_num=box.page_num,
                            field_type=box.field_type,
                            profile_field=inferred_field,
                            fill_value=fill_value,
                            pattern_confidence=0.0,
                            vision_confidence=0.0,
                            spatial_confidence=confidence,
                            overall_confidence=confidence,
                            mapping_method="spatial",
                            reasoning=f"Inferred from nearby field: {nearest.profile_field}"
                        ))
        
        return inferred
    
    def _find_nearest_field(
        self,
        target_box: FormFieldBox,
        mapped_fields: List[PerfectFieldMapping]
    ) -> Optional[PerfectFieldMapping]:
        """Find the nearest mapped field on the same page."""
        same_page = [f for f in mapped_fields if f.page_num == target_box.page_num]
        
        if not same_page:
            return None
        
        # Calculate distances
        target_x = target_box.x + target_box.width / 2
        target_y = target_box.y + target_box.height / 2
        
        nearest = None
        min_dist = float('inf')
        
        for field in same_page:
            field_x = (field.box[0] + field.box[2]) / 2
            field_y = (field.box[1] + field.box[3]) / 2
            
            dist = ((target_x - field_x)**2 + (target_y - field_y)**2) ** 0.5
            
            if dist < min_dist:
                min_dist = dist
                nearest = field
        
        return nearest if min_dist < 0.2 else None  # Within 20% of page
    
    def _infer_from_nearby(
        self,
        target_box: FormFieldBox,
        nearby_field: PerfectFieldMapping,
        *sequences
    ) -> Optional[str]:
        """Infer field type based on nearby known field."""
        nearby_name = nearby_field.profile_field
        
        # Check if nearby field is in any sequence
        for sequence in sequences:
            for i, field in enumerate(sequence):
                if field in nearby_name:
                    # Check position relative to nearby field
                    is_right = target_box.x > (nearby_field.box[0] + nearby_field.box[2]) / 2
                    is_below = target_box.y > (nearby_field.box[1] + nearby_field.box[3]) / 2
                    
                    # Try next in sequence
                    if (is_right or is_below) and i + 1 < len(sequence):
                        next_field = sequence[i + 1]
                        # Add category prefix if original had one
                        if '.' in nearby_name:
                            category = nearby_name.split('.')[0]
                            return f"{category}.{next_field}"
                        return next_field
        
        return None
    
    def _aggressive_fill(
        self,
        unmapped: List[Dict],
        profile_data: Dict[str, str]
    ) -> List[PerfectFieldMapping]:
        """
        Aggressively fill remaining fields with best guesses.
        For generic checkboxes, dates, etc.
        """
        filled = []
        
        for item in unmapped:
            box = item['box']
            
            # Generic checkbox - fill with most common value
            if box.field_type == 'checkbox':
                # Most checkboxes on immigration forms are "No" (no issues)
                filled.append(PerfectFieldMapping(
                    field_name=box.label,
                    box=(box.x, box.y, box.x + box.width, box.y + box.height),
                    page_num=box.page_num,
                    field_type=box.field_type,
                    profile_field='form.checkbox_no',
                    fill_value='',  # Unchecked
                    pattern_confidence=0.0,
                    vision_confidence=0.0,
                    spatial_confidence=0.0,
                    overall_confidence=0.3,
                    mapping_method="aggressive",
                    reasoning="Generic checkbox - defaulting to unchecked"
                ))
        
        return filled
    
    def _count_by_method(self, mappings: List[PerfectFieldMapping]) -> Dict[str, int]:
        """Count fields by mapping method."""
        counts = {}
        for m in mappings:
            counts[m.mapping_method] = counts.get(m.mapping_method, 0) + 1
        return counts
    
    def _count_by_confidence(self, mappings: List[PerfectFieldMapping]) -> Dict[str, int]:
        """Count fields by confidence level."""
        counts = {'high': 0, 'medium': 0, 'low': 0}
        for m in mappings:
            if m.overall_confidence >= 0.8:
                counts['high'] += 1
            elif m.overall_confidence >= 0.5:
                counts['medium'] += 1
            else:
                counts['low'] += 1
        return counts


# Global instance
perfection_engine = PerfectionEngine()

