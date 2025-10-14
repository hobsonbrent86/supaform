#!/usr/bin/env python3
"""
Custom Box Detection for Empty Form Fields
Uses computer vision to detect rectangular input boxes.
"""

import cv2
import numpy as np
from PIL import Image
import io
import logging
from typing import List, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class DetectedBox:
    """A detected rectangular box (form field)."""
    x: int  # Top-left x
    y: int  # Top-left y
    width: int
    height: int
    confidence: float = 0.9
    label: str = ""  # Field label (detected via OCR)
    
    def to_normalized(self, image_width: int, image_height: int) -> Tuple[float, float, float, float]:
        """Convert to normalized coordinates (0-1)."""
        return (
            self.x / image_width,
            self.y / image_height,
            (self.x + self.width) / image_width,
            (self.y + self.height) / image_height
        )

class FormBoxDetector:
    """Detect empty form boxes using computer vision."""
    
    def __init__(self):
        self.min_box_width = 40  # Minimum pixels (reduced for more sensitivity)
        self.min_box_height = 15  # Reduced for smaller boxes
        self.max_box_width = 800  # Increased for wider fields
        self.max_box_height = 150  # Increased for taller fields
    
    def detect_boxes(self, image_bytes: bytes) -> List[DetectedBox]:
        """
        Detect rectangular boxes in the image using edge detection and contour finding.
        """
        logger.info("🔍 Starting custom box detection...")
        
        try:
            # Convert bytes to PIL Image then to OpenCV format
            pil_image = Image.open(io.BytesIO(image_bytes))
            image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            height, width = gray.shape
            logger.info(f"   Image size: {width}x{height}")
            
            # Apply adaptive thresholding to handle different lighting
            binary = cv2.adaptiveThreshold(
                gray, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV,
                11, 2
            )
            
            # Detect edges
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            
            # Dilate edges to close gaps
            kernel = np.ones((3, 3), np.uint8)
            dilated = cv2.dilate(edges, kernel, iterations=1)
            
            # Find contours
            contours, _ = cv2.findContours(dilated, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
            
            logger.info(f"   Found {len(contours)} contours")
            
            # Filter for rectangular boxes
            boxes = []
            for contour in contours:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter by size
                if (self.min_box_width <= w <= self.max_box_width and
                    self.min_box_height <= h <= self.max_box_height):
                    
                    # Check if it's approximately rectangular
                    area = cv2.contourArea(contour)
                    rect_area = w * h
                    
                    if rect_area > 0:
                        rectangularity = area / rect_area
                        
                        # Must be at least 70% rectangular
                        if rectangularity > 0.7:
                            # Calculate aspect ratio
                            aspect_ratio = float(w) / h
                            
                            # Form fields are usually wider than tall (2:1 to 10:1 ratio)
                            if 2.0 <= aspect_ratio <= 10.0:
                                boxes.append(DetectedBox(
                                    x=x,
                                    y=y,
                                    width=w,
                                    height=h,
                                    confidence=0.85
                                ))
            
            # Remove duplicates and overlapping boxes
            boxes = self._remove_overlapping_boxes(boxes)
            
            # Sort by vertical position (top to bottom)
            boxes.sort(key=lambda b: b.y)
            
            logger.info(f"   ✅ Detected {len(boxes)} form field boxes")
            for i, box in enumerate(boxes, 1):
                logger.info(f"      Box {i}: ({box.x}, {box.y}) {box.width}x{box.height}")
            
            return boxes
            
        except Exception as e:
            logger.error(f"   ❌ Box detection failed: {e}", exc_info=True)
            return []
    
    def _remove_overlapping_boxes(self, boxes: List[DetectedBox]) -> List[DetectedBox]:
        """Remove boxes that significantly overlap with others."""
        if not boxes:
            return []
        
        # Sort by area (largest first) to keep larger boxes
        boxes_sorted = sorted(boxes, key=lambda b: b.width * b.height, reverse=True)
        
        result = []
        for box in boxes_sorted:
            # Check if this box overlaps significantly with any box already in result
            is_duplicate = False
            for kept_box in result:
                if self._boxes_overlap(box, kept_box, threshold=0.5):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                result.append(box)
        
        return result
    
    def _boxes_overlap(self, box1: DetectedBox, box2: DetectedBox, threshold: float = 0.5) -> bool:
        """Check if two boxes overlap more than threshold."""
        x1_min, y1_min = box1.x, box1.y
        x1_max, y1_max = box1.x + box1.width, box1.y + box1.height
        
        x2_min, y2_min = box2.x, box2.y
        x2_max, y2_max = box2.x + box2.width, box2.y + box2.height
        
        # Calculate intersection
        x_overlap = max(0, min(x1_max, x2_max) - max(x1_min, x2_min))
        y_overlap = max(0, min(y1_max, y2_max) - max(y1_min, y2_min))
        
        intersection = x_overlap * y_overlap
        
        area1 = box1.width * box1.height
        area2 = box2.width * box2.height
        
        if min(area1, area2) > 0:
            overlap_ratio = intersection / min(area1, area2)
            return overlap_ratio > threshold
        
        return False

