#!/usr/bin/env python3
"""
Advanced Form Field Detector
Combines multiple strategies for maximum reliability and accuracy.
Includes OpenAI-powered intelligent field mapping.
"""

from google.cloud import documentai_v1 as documentai
from PIL import Image, ImageDraw, ImageFont
import io
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from box_detector import FormBoxDetector, DetectedBox
from openai_field_mapper import openai_mapper

logger = logging.getLogger(__name__)

@dataclass
class FormField:
    """Represents a detected form field."""
    label: str
    box: Tuple[float, float, float, float]  # x1, y1, x2, y2 (normalized 0-1)
    confidence: float
    detection_method: str
    page_number: int = 0  # Which page this field is on (0-indexed)

class AdvancedFormDetector:
    """Multi-strategy form field detector."""
    
    def __init__(self, project_id: str, location: str):
        self.project_id = project_id
        self.location = location
        self.client = documentai.DocumentProcessorServiceClient()
        
    def detect_with_layout_parser(self, image_content: bytes, processor_id: str) -> List[FormField]:
        """
        Strategy 1: Use Layout Parser to detect form structure.
        Finds text blocks, tables, and form field regions.
        """
        logger.info("🔍 Strategy 1: Layout Parser Detection")
        
        try:
            # Detect mime type from content
            mime_type = self._detect_mime_type(image_content)
            logger.info(f"   Detected MIME type: {mime_type}")
            
            # Layout Parser ONLY supports PDF and TIFF - convert images to PDF
            if mime_type not in ['application/pdf', 'image/tiff']:
                logger.info(f"   Converting {mime_type} to PDF for Layout Parser")
                from PIL import Image
                import io as io_module
                
                img = Image.open(io_module.BytesIO(image_content))
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Convert to PDF
                buffer = io_module.BytesIO()
                img.save(buffer, format='PDF')
                image_content = buffer.getvalue()
                mime_type = 'application/pdf'
                logger.info(f"   ✅ Converted to PDF ({len(image_content)} bytes)")
            
            name = self.client.processor_path(self.project_id, self.location, processor_id)
            
            request = documentai.ProcessRequest(
                name=name,
                raw_document=documentai.RawDocument(
                    content=image_content,
                    mime_type=mime_type
                )
            )
            
            result = self.client.process_document(request=request)
            document = result.document
            
            fields = []
            logger.info(f"   Found {len(document.pages)} page(s)")
            
            for page in document.pages:
                # Extract form fields from layout blocks
                if hasattr(page, 'form_fields'):
                    logger.info(f"   Found {len(page.form_fields)} form fields")
                    for field in page.form_fields:
                        field_name = self._get_text_from_layout(field.field_name, document.text)
                        field_value_box = self._get_bounding_box(field.field_value.bounding_poly)
                        
                        if field_value_box:
                            fields.append(FormField(
                                label=field_name.strip(),
                                box=field_value_box,
                                confidence=field.field_name.confidence if hasattr(field.field_name, 'confidence') else 0.9,
                                detection_method="layout_parser"
                            ))
                            logger.info(f"      ✓ Field: '{field_name}' at {field_value_box}")
                
                # Also check text blocks and look for patterns
                if hasattr(page, 'blocks'):
                    logger.info(f"   Found {len(page.blocks)} blocks")
                    fields.extend(self._detect_fields_from_blocks(page.blocks, document.text))
            
            logger.info(f"   ✅ Layout Parser found {len(fields)} fields")
            return fields
            
        except Exception as e:
            logger.error(f"   ❌ Layout Parser failed: {e}")
            return []
    
    def detect_with_ocr_and_boxes(self, image_content: bytes) -> List[FormField]:
        """
        Strategy 2: OCR + Computer Vision Box Detection.
        1. Use OCR to find all text (labels)
        2. Detect empty rectangular regions (boxes)
        3. Match labels with nearby boxes
        """
        logger.info("🔍 Strategy 2: OCR + Box Detection")
        
        try:
            # Detect mime type from content
            mime_type = self._detect_mime_type(image_content)
            
            # Layout Parser needs PDF or TIFF
            if mime_type not in ['application/pdf', 'image/tiff']:
                logger.info(f"   Converting {mime_type} to PDF")
                from PIL import Image
                import io as io_module
                img = Image.open(io_module.BytesIO(image_content))
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                buffer = io_module.BytesIO()
                img.save(buffer, format='PDF')
                image_content = buffer.getvalue()
                mime_type = 'application/pdf'
            
            # Use Document AI OCR Processor
            # For now, we'll use the Layout Parser with text extraction
            name = self.client.processor_path(self.project_id, self.location, "bc422946279a2520")
            
            request = documentai.ProcessRequest(
                name=name,
                raw_document=documentai.RawDocument(
                    content=image_content,
                    mime_type=mime_type
                )
            )
            
            result = self.client.process_document(request=request)
            document = result.document
            
            fields = []
            
            # Extract all text with positions
            text_elements = []
            for page in document.pages:
                if hasattr(page, 'tokens'):
                    for token in page.tokens:
                        text = self._get_text_from_layout(token.layout, document.text)
                        box = self._get_bounding_box(token.layout.bounding_poly)
                        if text and box:
                            text_elements.append({
                                'text': text,
                                'box': box,
                                'confidence': token.layout.confidence if hasattr(token.layout, 'confidence') else 0.8
                            })
                
                # Detect visual separators and boxes
                if hasattr(page, 'visual_elements'):
                    logger.info(f"   Found {len(page.visual_elements)} visual elements")
            
            # Match text labels with nearby empty regions
            fields = self._match_labels_with_boxes(text_elements)
            
            logger.info(f"   ✅ OCR + Box Detection found {len(fields)} fields")
            return fields
            
        except Exception as e:
            logger.error(f"   ❌ OCR + Box Detection failed: {e}")
            return []
    
    def detect_with_form_parser(self, image_content: bytes, processor_id: str) -> List[FormField]:
        """
        Strategy 3: Form Parser (for pre-filled forms).
        Good fallback for forms with existing data.
        """
        logger.info("🔍 Strategy 3: Form Parser Detection")
        
        try:
            # Form Parser is more flexible with mime types, but let's still detect properly
            mime_type = self._detect_mime_type(image_content)
            
            # If it's not a supported format, convert to JPEG
            if mime_type not in ["image/png", "image/jpeg", "image/tiff", "image/gif", "application/pdf"]:
                logger.info(f"   Converting from {mime_type} to JPEG for Form Parser")
                from PIL import Image
                import io as io_module
                img = Image.open(io_module.BytesIO(image_content))
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                buffer = io_module.BytesIO()
                img.save(buffer, format='JPEG', quality=95)
                image_content = buffer.getvalue()
                mime_type = "image/jpeg"
            
            name = self.client.processor_path(self.project_id, self.location, processor_id)
            
            request = documentai.ProcessRequest(
                name=name,
                raw_document=documentai.RawDocument(
                    content=image_content,
                    mime_type=mime_type
                )
            )
            
            result = self.client.process_document(request=request)
            document = result.document
            
            fields = []
            
            for entity in document.entities:
                if hasattr(entity, 'properties') and len(entity.properties) > 0:
                    for prop in entity.properties:
                        if hasattr(prop, 'page_anchor') and prop.page_anchor and prop.page_anchor.page_refs:
                            prop_ref = prop.page_anchor.page_refs[0]
                            if hasattr(prop_ref, 'bounding_poly') and prop_ref.bounding_poly:
                                box = self._get_bounding_box(prop_ref.bounding_poly)
                                # Extract page number from page_ref
                                page_num = prop_ref.page if hasattr(prop_ref, 'page') else 0
                                if box:
                                    fields.append(FormField(
                                        label=prop.type_ if hasattr(prop, 'type_') else 'unknown',
                                        box=box,
                                        confidence=prop.confidence if hasattr(prop, 'confidence') else 0.7,
                                        detection_method="form_parser",
                                        page_number=page_num
                                    ))
            
            logger.info(f"   ✅ Form Parser found {len(fields)} fields")
            return fields
            
        except Exception as e:
            logger.error(f"   ❌ Form Parser failed: {e}")
            return []
    
    def detect_with_custom_box_detection(self, image_content: bytes, use_ocr_labels: bool = True) -> List[FormField]:
        """
        Strategy 4: Custom Computer Vision Box Detection with OCR label detection.
        Detects empty rectangular form fields and reads nearby labels.
        
        Args:
            image_content: Image bytes
            use_ocr_labels: If True, uses OCR to find labels near boxes
        """
        logger.info("🔍 Strategy 4: Custom Box Detection (Computer Vision)")
        
        try:
            detector = FormBoxDetector()
            detected_boxes = detector.detect_boxes(image_content)
            
            # If OCR label detection is enabled, try to find labels near boxes
            if use_ocr_labels and detected_boxes:
                logger.info("   🔍 Attempting to read labels near detected boxes...")
                detected_boxes = self._add_labels_to_boxes(image_content, detected_boxes)
            
            fields = []
            for i, box in enumerate(detected_boxes):
                # Get image dimensions to normalize coordinates
                from PIL import Image
                import io as io_module
                img = Image.open(io_module.BytesIO(image_content))
                img_width, img_height = img.size
                
                # Convert to normalized coordinates
                norm_box = box.to_normalized(img_width, img_height)
                
                # Use the detected label if available, otherwise use generic name
                label = box.label if box.label else f"field_{i+1}"
                
                fields.append(FormField(
                    label=label,
                    box=norm_box,
                    confidence=box.confidence,
                    detection_method="custom_box_detection",
                    page_number=0  # Custom box detection only works on single images
                ))
            
            logger.info(f"   ✅ Custom Box Detection found {len(fields)} fields")
            return fields
            
        except Exception as e:
            logger.error(f"   ❌ Custom Box Detection failed: {e}")
            return []
    
    def detect_all_strategies(self, image_content: bytes, 
                            layout_processor_id: str,
                            form_processor_id: str) -> List[FormField]:
        """
        Run all detection strategies and combine results.
        Returns the most comprehensive and accurate set of fields.
        """
        logger.info("🎯 Running ALL detection strategies...")
        
        all_fields = []
        
        # Strategy 1: Layout Parser
        fields_layout = self.detect_with_layout_parser(image_content, layout_processor_id)
        all_fields.extend(fields_layout)
        
        # Strategy 2: OCR + Box Detection
        fields_ocr = self.detect_with_ocr_and_boxes(image_content)
        all_fields.extend(fields_ocr)
        
        # Strategy 3: Form Parser
        fields_form = self.detect_with_form_parser(image_content, form_processor_id)
        all_fields.extend(fields_form)
        
        # Strategy 4: Custom Box Detection (NEW - for empty form fields!)
        fields_custom = self.detect_with_custom_box_detection(image_content)
        all_fields.extend(fields_custom)
        
        # Deduplicate and merge overlapping fields
        merged_fields = self._merge_duplicate_fields(all_fields)
        
        logger.info(f"📊 Total unique fields detected: {len(merged_fields)}")
        for i, field in enumerate(merged_fields, 1):
            logger.info(f"   {i}. '{field.label}' (confidence: {field.confidence:.2f}, method: {field.detection_method})")
        
        return merged_fields
    
    def _get_text_from_layout(self, layout, document_text: str) -> str:
        """Extract text from a layout element."""
        if not hasattr(layout, 'text_anchor'):
            return ""
        
        text_anchor = layout.text_anchor
        if not hasattr(text_anchor, 'text_segments') or not text_anchor.text_segments:
            return ""
        
        text = ""
        for segment in text_anchor.text_segments:
            start = int(segment.start_index) if hasattr(segment, 'start_index') else 0
            end = int(segment.end_index) if hasattr(segment, 'end_index') else 0
            text += document_text[start:end]
        
        return text
    
    def _get_bounding_box(self, bounding_poly) -> Optional[Tuple[float, float, float, float]]:
        """Convert bounding poly to normalized box coordinates (x1, y1, x2, y2)."""
        if not bounding_poly or not hasattr(bounding_poly, 'normalized_vertices'):
            return None
        
        vertices = bounding_poly.normalized_vertices
        if len(vertices) < 2:
            return None
        
        x_coords = [v.x for v in vertices]
        y_coords = [v.y for v in vertices]
        
        return (min(x_coords), min(y_coords), max(x_coords), max(y_coords))
    
    def _detect_fields_from_blocks(self, blocks, document_text: str) -> List[FormField]:
        """Detect fields from text blocks by looking for label patterns."""
        fields = []
        
        # Common field label patterns
        field_patterns = [
            'name', 'first', 'last', 'address', 'street', 'city', 'state', 'zip',
            'postal', 'phone', 'email', 'date', 'birth', 'emergency', 'contact',
            'relationship', 'work', 'number', 'applicant', 'mailing'
        ]
        
        for block in blocks:
            text = self._get_text_from_layout(block.layout, document_text).lower()
            
            # Check if this block contains a field label
            if any(pattern in text for pattern in field_patterns):
                box = self._get_bounding_box(block.layout.bounding_poly)
                if box:
                    # Estimate the input box location (typically below or to the right)
                    input_box = self._estimate_input_box_location(box)
                    fields.append(FormField(
                        label=text.strip(),
                        box=input_box,
                        confidence=0.7,
                        detection_method="block_analysis"
                    ))
        
        return fields
    
    def _estimate_input_box_location(self, label_box: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
        """Estimate where the input box is based on label position."""
        x1, y1, x2, y2 = label_box
        
        # Assume input box is below the label
        input_y1 = y2 + 0.005  # Small gap
        input_y2 = input_y1 + 0.03  # Standard input height
        
        return (x1, input_y1, x2, input_y2)
    
    def _match_labels_with_boxes(self, text_elements: List[Dict]) -> List[FormField]:
        """Match text labels with nearby empty regions."""
        fields = []
        
        # Sort by vertical position
        text_elements_sorted = sorted(text_elements, key=lambda x: x['box'][1])
        
        for i, elem in enumerate(text_elements_sorted):
            text = elem['text'].lower()
            
            # Check if this looks like a label
            if any(keyword in text for keyword in ['name', 'address', 'phone', 'email', 'date']):
                # Look for the next element (likely the input box)
                if i + 1 < len(text_elements_sorted):
                    next_elem = text_elements_sorted[i + 1]
                    
                    # If next element is close and empty/placeholder
                    if self._is_nearby(elem['box'], next_elem['box']):
                        fields.append(FormField(
                            label=text,
                            box=next_elem['box'],
                            confidence=elem['confidence'],
                            detection_method="ocr_matching"
                        ))
        
        return fields
    
    def _is_nearby(self, box1: Tuple, box2: Tuple, threshold: float = 0.05) -> bool:
        """Check if two boxes are close to each other."""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        # Check vertical distance
        vertical_dist = abs(y1_2 - y2_1)
        
        return vertical_dist < threshold
    
    def _detect_mime_type(self, content: bytes) -> str:
        """Detect MIME type from file content."""
        if content.startswith(b'\x89PNG'):
            return 'image/png'
        elif content.startswith(b'\xff\xd8\xff'):
            return 'image/jpeg'
        elif content.startswith(b'GIF87a') or content.startswith(b'GIF89a'):
            return 'image/gif'
        elif content.startswith(b'%PDF'):
            return 'application/pdf'
        elif content.startswith(b'II*\x00') or content.startswith(b'MM\x00*'):
            return 'image/tiff'
        elif content.startswith(b'RIFF') and b'WEBP' in content[:20]:
            # WEBP - convert to PNG for Document AI
            logger.info("   WEBP detected - will convert to PNG")
            return 'image/webp'  # Will be converted
        else:
            logger.warning(f"   Unknown format, defaulting to image/png")
            return 'image/png'
    
    def _merge_duplicate_fields(self, fields: List[FormField]) -> List[FormField]:
        """Merge overlapping or duplicate field detections."""
        if not fields:
            return []
        
        # Sort by confidence
        fields_sorted = sorted(fields, key=lambda x: x.confidence, reverse=True)
        
        merged = []
        used = set()
        
        for field in fields_sorted:
            # Check if this overlaps with any already merged field
            is_duplicate = False
            for merged_field in merged:
                if self._boxes_overlap(field.box, merged_field.box):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                merged.append(field)
        
        return merged
    
    def _boxes_overlap(self, box1: Tuple, box2: Tuple, threshold: float = 0.3) -> bool:
        """Check if two boxes overlap significantly."""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        # Calculate intersection
        x_overlap = max(0, min(x2_1, x2_2) - max(x1_1, x1_2))
        y_overlap = max(0, min(y2_1, y2_2) - max(y1_1, y1_2))
        
        intersection = x_overlap * y_overlap
        
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        
        # Check if intersection is significant relative to smaller box
        if min(area1, area2) > 0:
            overlap_ratio = intersection / min(area1, area2)
            return overlap_ratio > threshold
        
        return False
    
    def _add_labels_to_boxes(self, image_content: bytes, detected_boxes: List[DetectedBox]) -> List[DetectedBox]:
        """
        Use OCR to find text labels near detected boxes.
        
        Args:
            image_content: Image bytes
            detected_boxes: List of detected boxes
            
        Returns:
            List of boxes with labels added
        """
        try:
            # Use Document AI OCR to get all text with positions
            from google.cloud import documentai_v1 as documentai
            
            # Normalize image for OCR
            mime_type = self._detect_mime_type(image_content)
            if mime_type.startswith('image/webp'):
                from PIL import Image
                import io as io_module
                img = Image.open(io_module.BytesIO(image_content))
                buffer = io_module.BytesIO()
                img.save(buffer, format='PNG')
                image_content = buffer.getvalue()
                mime_type = 'image/png'
            
            # Create a simple OCR processor request
            client = documentai.DocumentProcessorServiceClient()
            name = client.processor_path(self.project_id, self.location, "7329cb40b87389cd")  # Form Parser for OCR
            
            request = documentai.ProcessRequest(
                name=name,
                raw_document=documentai.RawDocument(
                    content=image_content,
                    mime_type=mime_type
                )
            )
            
            result = client.process_document(request=request)
            document = result.document
            
            # Extract all text with positions
            text_positions = []
            if document.pages:
                for page in document.pages:
                    if hasattr(page, 'tokens'):
                        for token in page.tokens:
                            text = self._get_text_from_layout(token.layout, document.text)
                            box = self._get_bounding_box(token.layout.bounding_poly)
                            if text and box:
                                text_positions.append({
                                    'text': text.strip(),
                                    'box': box,  # normalized coords
                                    'center_y': (box[1] + box[3]) / 2,
                                    'center_x': (box[0] + box[2]) / 2
                                })
            
            # For each detected box, find labels above/left of it
            for detected_box in detected_boxes:
                # Convert detected box to normalized coords
                from PIL import Image
                img = Image.open(io.BytesIO(image_content))
                width, height = img.size
                
                box_x1 = detected_box.x / width
                box_y1 = detected_box.y / height
                box_x2 = (detected_box.x + detected_box.width) / width
                box_y2 = (detected_box.y + detected_box.height) / height
                
                # Find text above OR to the left of this box
                # Check multiple positions: above (primary) and left (secondary)
                candidates = []
                for text_pos in text_positions:
                    # Check if text is above the box
                    if text_pos['center_y'] < box_y1:
                        # Text should be horizontally aligned
                        if text_pos['center_x'] >= box_x1 - 0.1 and text_pos['center_x'] <= box_x2 + 0.05:
                            distance = box_y1 - text_pos['box'][3]  # distance from text bottom to box top
                            if distance < 0.05 and distance >= -0.01:  # Relaxed distance threshold
                                candidates.append((text_pos['text'], distance, 'above'))
                    
                    # Also check if text is to the left of the box (same vertical level)
                    elif abs(text_pos['center_y'] - (box_y1 + box_y2) / 2) < 0.02:  # Same horizontal line
                        if text_pos['center_x'] < box_x1:  # To the left
                            distance = box_x1 - text_pos['box'][2]  # distance from text right to box left
                            if distance < 0.15 and distance >= 0:  # Within 15% of image width
                                # Add higher penalty for left-side labels (less preferred)
                                candidates.append((text_pos['text'], distance + 0.1, 'left'))
                
                # Combine nearby text as label
                if candidates:
                    # Sort by distance (closest first)
                    candidates.sort(key=lambda x: x[1])
                    # Take up to 3 closest text pieces for better context
                    label_parts = [c[0] for c in candidates[:3]]
                    raw_label = ' '.join(label_parts)
                    
                    # Filter out administrative/header text that's not actual field labels
                    skip_labels = [
                        'omb', 'homeland', 'security', 'receipt', 'completed', 'approved',
                        'returned', 'pdr', 'use only', 'official', 'form', 'page', 'continued',
                        'section', 'part', 'instructions', 'see', 'please', 'fill', 'complete',
                        'attach', 'attached', 'remarks', 'representative', 'attorney',
                        'uscis', 'department', 'immigration', 'select', 'check', 'yes', 'no'
                    ]
                    
                    label_lower = raw_label.lower()
                    is_admin = any(skip in label_lower for skip in skip_labels)
                    is_too_short = len(raw_label.strip()) < 2
                    
                    if not is_admin and not is_too_short:
                        # Clean label with OpenAI if available
                        if openai_mapper.is_available():
                            cleaned_label = openai_mapper.enhance_field_label(raw_label)
                            detected_box.label = cleaned_label
                            logger.info(f"      Found label: '{raw_label}' → '{cleaned_label}'")
                        else:
                            detected_box.label = raw_label
                            logger.info(f"      Found label: '{raw_label}'")
                    else:
                        logger.info(f"      Skipped admin label: '{raw_label}'")
            
            return detected_boxes
            
        except Exception as e:
            logger.error(f"      ❌ Error adding labels: {e}")
            return detected_boxes

