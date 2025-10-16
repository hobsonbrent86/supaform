#!/usr/bin/env python3
"""
GPT-4 Vision Field Analyzer
Uses AI vision to understand VISUAL context of ambiguous fields.
For when pattern matching isn't enough - we need to SEE the form.
"""

import os
import base64
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from openai import OpenAI
import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

@dataclass
class VisualFieldContext:
    """Context information extracted from visual analysis."""
    field_purpose: str
    suggested_mapping: str
    confidence: float
    reasoning: str
    nearby_text: str

class VisionFieldAnalyzer:
    """
    Uses GPT-4 Vision to analyze fields that can't be mapped by patterns.
    This is the ULTIMATE weapon for 100% coverage.
    """
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("⚠️ OPENAI_API_KEY not found - Vision analysis disabled")
            self.client = None
        else:
            self.client = OpenAI(api_key=api_key)
            logger.info("✅ GPT-4 Vision analyzer initialized")
    
    def is_available(self) -> bool:
        """Check if vision analysis is available."""
        return self.client is not None
    
    def analyze_field_region(
        self,
        pdf_bytes: bytes,
        page_num: int,
        field_box: Tuple[float, float, float, float],
        field_name: str,
        expand_factor: float = 2.0
    ) -> Optional[VisualFieldContext]:
        """
        Analyze a specific field region using GPT-4 Vision.
        Captures the field AND surrounding context to understand purpose.
        
        Args:
            pdf_bytes: PDF content
            page_num: Page number (0-indexed)
            field_box: Normalized coordinates (x, y, x2, y2)
            field_name: The field name from AcroForm
            expand_factor: How much to expand capture area (2.0 = 2x larger)
            
        Returns:
            Visual context analysis or None
        """
        if not self.is_available():
            return None
        
        try:
            # Extract region as image
            region_img = self._extract_field_region(
                pdf_bytes, page_num, field_box, expand_factor
            )
            
            if not region_img:
                return None
            
            # Encode for GPT-4 Vision
            img_b64 = base64.b64encode(region_img).decode('utf-8')
            
            # Analyze with GPT-4 Vision
            prompt = f"""You are an expert at analyzing government immigration forms.

This is a field from an I-130 immigration form with the technical name: "{field_name}"

The image shows the field AND its surrounding context (labels, instructions, nearby fields).

YOUR TASK:
1. What is this field asking for? (Look at nearby labels, instructions)
2. What profile data should fill this field?
3. How confident are you? (0-1)
4. What nearby text gives you context?

Return ONLY a JSON object:
{{
    "field_purpose": "What is this field for?",
    "suggested_mapping": "profile_field_name",
    "confidence": 0.95,
    "reasoning": "Why you think this",
    "nearby_text": "Key text you see near the field"
}}

Common profile fields:
- applicant.first_name, applicant.last_name, applicant.middle_name
- applicant.date_of_birth, applicant.date_of_marriage
- applicant.street_address_1, applicant.city, applicant.state, applicant.zip_code
- applicant.alien_number, applicant.ssn, applicant.passport_number
- applicant.phone_mobile, applicant.email
- applicant.eye_color, applicant.hair_color, applicant.height_feet, applicant.weight
- relationship.date_of_marriage, relationship.type
- form.checkbox_yes, form.checkbox_no (for yes/no checkboxes)

If it's a signature field or barcode, set confidence to 0.0."""

            response = self.client.chat.completions.create(
                model="gpt-4o",  # Vision-capable model
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{img_b64}",
                                    "detail": "high"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=500,
                temperature=0.1
            )
            
            # Parse response
            import json
            result_text = response.choices[0].message.content.strip()
            
            # Extract JSON (might be wrapped in markdown)
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(result_text)
            
            logger.info(f"   🔍 Vision: '{field_name}' → {result['suggested_mapping']} (confidence: {result['confidence']:.2f})")
            logger.info(f"      Reasoning: {result['reasoning'][:100]}")
            
            return VisualFieldContext(
                field_purpose=result['field_purpose'],
                suggested_mapping=result['suggested_mapping'],
                confidence=result['confidence'],
                reasoning=result['reasoning'],
                nearby_text=result.get('nearby_text', '')
            )
            
        except Exception as e:
            logger.error(f"   ❌ Vision analysis error: {e}")
            return None
    
    def _extract_field_region(
        self,
        pdf_bytes: bytes,
        page_num: int,
        field_box: Tuple[float, float, float, float],
        expand_factor: float = 2.0
    ) -> Optional[bytes]:
        """
        Extract a region around the field as a PNG image.
        Expands the region to capture surrounding context.
        """
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            page = doc[page_num]
            
            # Get page dimensions
            page_rect = page.rect
            width = page_rect.width
            height = page_rect.height
            
            # Convert normalized coords to points
            x1, y1, x2, y2 = field_box
            x1_pt = x1 * width
            y1_pt = y1 * height
            x2_pt = x2 * width
            y2_pt = y2 * height
            
            # Expand the region to capture context
            box_width = x2_pt - x1_pt
            box_height = y2_pt - y1_pt
            
            expand_x = box_width * (expand_factor - 1) / 2
            expand_y = box_height * (expand_factor - 1) / 2
            
            # Expanded coordinates (clamped to page bounds)
            clip_x1 = max(0, x1_pt - expand_x)
            clip_y1 = max(0, y1_pt - expand_y)
            clip_x2 = min(width, x2_pt + expand_x)
            clip_y2 = min(height, y2_pt + expand_y)
            
            # Create clip rectangle
            clip = fitz.Rect(clip_x1, clip_y1, clip_x2, clip_y2)
            
            # Render region at high DPI
            mat = fitz.Matrix(3, 3)  # 216 DPI
            pix = page.get_pixmap(matrix=mat, clip=clip)
            
            # Convert to PNG bytes
            png_bytes = pix.tobytes("png")
            
            doc.close()
            return png_bytes
            
        except Exception as e:
            logger.error(f"   ❌ Error extracting region: {e}")
            return None
    
    def batch_analyze_unmapped_fields(
        self,
        pdf_bytes: bytes,
        unmapped_fields: List[Dict]
    ) -> Dict[str, VisualFieldContext]:
        """
        Analyze multiple unmapped fields in batch.
        Returns mapping of field_name -> VisualFieldContext
        """
        if not self.is_available():
            logger.warning("   Vision analysis not available - skipping")
            return {}
        
        results = {}
        
        logger.info(f"🔍 Running GPT-4 Vision analysis on {len(unmapped_fields)} unmapped fields...")
        
        for i, field_info in enumerate(unmapped_fields, 1):
            field_name = field_info['name']
            page_num = field_info['page_num']
            box = field_info['box']
            
            logger.info(f"   Analyzing {i}/{len(unmapped_fields)}: {field_name}")
            
            context = self.analyze_field_region(
                pdf_bytes, page_num, box, field_name
            )
            
            if context and context.confidence > 0.5:
                results[field_name] = context
        
        logger.info(f"   ✅ Vision analysis complete: {len(results)} fields mapped")
        return results


# Global instance
vision_analyzer = VisionFieldAnalyzer()

