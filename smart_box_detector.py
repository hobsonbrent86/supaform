#!/usr/bin/env python3
"""
Smart Box Detector - The RIGHT Way
Detects ACTUAL empty form field boxes, not labels.
"""

import cv2
import numpy as np
from PIL import Image
import io
import logging
from typing import List, Tuple, Dict
from dataclasses import dataclass
import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

@dataclass
class FormFieldBox:
    """An ACTUAL empty form field box with its label."""
    x: float  # Normalized 0-1
    y: float
    width: float
    height: float
    label: str = ""
    field_type: str = "text"  # text, checkbox, or radio
    confidence: float = 0.9
    page_num: int = 0
    
class SmartBoxDetector:
    """
    Detects ACTUAL empty boxes on forms using computer vision.
    NOT the labels - the actual boxes you fill in.
    """
    
    def __init__(self):
        # Tuned for government forms like I-130
        self.min_box_width = 30  # pixels
        self.min_box_height = 10
        self.max_box_width = 1000
        self.max_box_height = 200
        
        # Checkbox detection
        self.checkbox_min = 15  # Small square boxes
        self.checkbox_max = 40
        
    def detect_from_pdf(self, pdf_bytes: bytes) -> List[FormFieldBox]:
        """
        Detect all form fields from a PDF.
        Returns boxes with actual coordinates of fillable areas.
        """
        logger.info("🎯 Starting SMART box detection (detecting actual input areas)")
        
        try:
            # Check if PDF has AcroForm fields first
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            
            # Method 1: Native PDF Form Fields (100% accurate if available)
            acroform_fields = self._detect_acroform_fields(doc)
            if acroform_fields:
                logger.info(f"   ✅ Found {len(acroform_fields)} native PDF form fields - using those!")
                doc.close()
                return acroform_fields
            
            # Method 2: Visual box detection (for scanned/flat PDFs)
            logger.info("   No AcroForm fields found - using visual detection")
            visual_boxes = self._detect_visual_boxes(doc)
            doc.close()
            
            logger.info(f"   ✅ Detected {len(visual_boxes)} fillable boxes")
            return visual_boxes
            
        except Exception as e:
            logger.error(f"   ❌ Smart box detection failed: {e}", exc_info=True)
            return []
    
    def _detect_acroform_fields(self, doc: fitz.Document) -> List[FormFieldBox]:
        """
        Detect native PDF form fields (AcroForms).
        These are PERFECT - we know exactly where the input goes.
        """
        all_fields = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            widgets = list(page.widgets())  # Convert generator to list
            
            if not widgets:
                continue
                
            logger.info(f"   📋 Page {page_num + 1}: Found {len(widgets)} AcroForm fields")
            
            page_width = page.rect.width
            page_height = page.rect.height
            
            for widget in widgets:
                # Get field info
                field_name = widget.field_name or f"field_{len(all_fields)}"
                field_type = widget.field_type_string.lower()
                rect = widget.rect
                
                # Normalize coordinates
                x = rect.x0 / page_width
                y = rect.y0 / page_height
                width = (rect.x1 - rect.x0) / page_width
                height = (rect.y1 - rect.y0) / page_height
                
                # Map PDF field types to our types
                our_field_type = "text"
                if "checkbox" in field_type or "button" in field_type:
                    our_field_type = "checkbox"
                
                # Store BOTH the original AcroForm name and a semantic label
                # The AcroForm name will be used for matching
                all_fields.append(FormFieldBox(
                    x=x,
                    y=y,
                    width=width,
                    height=height,
                    label=field_name,  # Keep original AcroForm name for intelligent matching
                    field_type=our_field_type,
                    confidence=1.0,
                    page_num=page_num
                ))
        
        return all_fields
    
    def _detect_visual_boxes(self, doc: fitz.Document) -> List[FormFieldBox]:
        """
        Detect boxes visually using computer vision.
        For scanned/flat PDFs without AcroForm fields.
        """
        all_boxes = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            
            # Render page to image at high DPI for better detection
            mat = fitz.Matrix(3, 3)  # 216 DPI (72 * 3)
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            
            # Detect boxes on this page
            page_boxes = self._detect_boxes_in_image(img_data, page_num)
            
            # Get OCR text to find labels
            page_boxes = self._match_labels_to_boxes(doc, page_num, page_boxes)
            
            all_boxes.extend(page_boxes)
            logger.info(f"   📄 Page {page_num + 1}: Detected {len(page_boxes)} boxes")
        
        return all_boxes
    
    def _detect_boxes_in_image(self, img_bytes: bytes, page_num: int) -> List[FormFieldBox]:
        """
        Use OpenCV to find actual empty rectangular regions.
        These are the FILLABLE AREAS, not the labels.
        """
        # Convert to OpenCV format
        pil_image = Image.open(io.BytesIO(img_bytes))
        img = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        height, width = gray.shape
        
        # Strategy 1: Find horizontal and vertical lines
        # Form boxes are made of lines!
        horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
        vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
        
        # Detect horizontal lines
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
        horizontal = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, horizontal_kernel, iterations=2)
        vertical = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, vertical_kernel, iterations=2)
        
        # Combine to get box regions
        combined = cv2.add(horizontal, vertical)
        
        # Find contours (these are potential box boundaries)
        contours, _ = cv2.findContours(combined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        boxes = []
        
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filter by size
            if not (self.min_box_width <= w <= self.max_box_width and
                    self.min_box_height <= h <= self.max_box_height):
                continue
            
            # Check aspect ratio
            aspect = w / h if h > 0 else 0
            
            # Detect checkboxes (square, small)
            if (self.checkbox_min <= w <= self.checkbox_max and
                self.checkbox_min <= h <= self.checkbox_max and
                0.7 <= aspect <= 1.3):
                field_type = "checkbox"
                confidence = 0.95
            # Detect text fields (wide, rectangular)
            elif aspect >= 2.0:
                field_type = "text"
                confidence = 0.85
            else:
                continue  # Skip ambiguous shapes
            
            # Normalize coordinates to 0-1
            norm_x = x / width
            norm_y = y / height
            norm_w = w / width
            norm_h = h / height
            
            boxes.append(FormFieldBox(
                x=norm_x,
                y=norm_y,
                width=norm_w,
                height=norm_h,
                label="",
                field_type=field_type,
                confidence=confidence,
                page_num=page_num
            ))
        
        # Remove overlapping boxes
        boxes = self._remove_overlaps(boxes)
        
        return boxes
    
    def _match_labels_to_boxes(self, doc: fitz.Document, page_num: int, boxes: List[FormFieldBox]) -> List[FormFieldBox]:
        """
        Use PyMuPDF's text extraction to find labels near each box.
        """
        if not boxes:
            return boxes
        
        page = doc[page_num]
        page_width = page.rect.width
        page_height = page.rect.height
        
        # Get all text blocks with positions
        blocks = page.get_text("dict")["blocks"]
        text_items = []
        
        for block in blocks:
            if "lines" in block:
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"].strip()
                        if text and len(text) > 1:  # Skip single chars
                            bbox = span["bbox"]
                            text_items.append({
                                "text": text,
                                "x": bbox[0] / page_width,
                                "y": bbox[1] / page_height,
                                "x2": bbox[2] / page_width,
                                "y2": bbox[3] / page_height
                            })
        
        # For each box, find the closest label
        for box in boxes:
            best_label = ""
            best_distance = float('inf')
            
            box_center_x = box.x + box.width / 2
            box_center_y = box.y + box.height / 2
            
            for text_item in text_items:
                text_x = (text_item["x"] + text_item["x2"]) / 2
                text_y = (text_item["y"] + text_item["y2"]) / 2
                
                # Calculate distance
                dx = box_center_x - text_x
                dy = box_center_y - text_y
                distance = (dx**2 + dy**2) ** 0.5
                
                # Prefer text to the LEFT or ABOVE the box
                is_left = text_x < box.x and abs(dy) < 0.02  # Same line, to the left
                is_above = text_y < box.y and abs(dx) < 0.05  # Same column, above
                
                if (is_left or is_above) and distance < best_distance and distance < 0.1:
                    best_label = text_item["text"]
                    best_distance = distance
            
            if best_label:
                # Clean up label
                box.label = best_label.strip(":").strip()
        
        return boxes
    
    def _remove_overlaps(self, boxes: List[FormFieldBox]) -> List[FormFieldBox]:
        """Remove overlapping boxes, keeping the most confident ones."""
        if not boxes:
            return []
        
        # Sort by confidence
        sorted_boxes = sorted(boxes, key=lambda b: b.confidence, reverse=True)
        
        result = []
        for box in sorted_boxes:
            # Check if it overlaps with any kept box
            overlaps = False
            for kept in result:
                if self._boxes_overlap(box, kept):
                    overlaps = True
                    break
            
            if not overlaps:
                result.append(box)
        
        return result
    
    def _boxes_overlap(self, box1: FormFieldBox, box2: FormFieldBox, threshold: float = 0.5) -> bool:
        """Check if two boxes overlap significantly."""
        # Calculate intersection
        x_overlap = max(0, min(box1.x + box1.width, box2.x + box2.width) - max(box1.x, box2.x))
        y_overlap = max(0, min(box1.y + box1.height, box2.y + box2.height) - max(box1.y, box2.y))
        
        intersection = x_overlap * y_overlap
        
        area1 = box1.width * box1.height
        area2 = box2.width * box2.height
        
        if min(area1, area2) > 0:
            overlap_ratio = intersection / min(area1, area2)
            return overlap_ratio > threshold
        
        return False

