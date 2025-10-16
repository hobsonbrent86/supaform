#!/usr/bin/env python3
"""
Automated Form Detection Testing
Rapidly iterate and test form field detection without UI.
"""

import sys
import logging
from PIL import Image, ImageDraw, ImageFont
import io
from advanced_form_detector import AdvancedFormDetector

# Configure logging to see everything
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)
logger = logging.getLogger(__name__)

PROJECT_ID = "chatbot-443918"
LOCATION = "us"
FORM_PROCESSOR_ID = "7329cb40b87389cd"
LAYOUT_PROCESSOR_ID = "bc422946279a2520"
TEST_VALUE = "10101010101010101"

def test_form_detection(image_path: str, output_path: str = "test_output.png"):
    """
    Test form detection on a given image.
    Shows detailed results and saves annotated output.
    """
    logger.info(f"🧪 TESTING FORM DETECTION ON: {image_path}")
    logger.info("=" * 80)
    
    try:
        # Load image
        with open(image_path, 'rb') as f:
            image_content = f.read()
        
        logger.info(f"✅ Loaded image: {len(image_content)} bytes")
        
        # Create detector
        detector = AdvancedFormDetector(PROJECT_ID, LOCATION)
        
        # Run all detection strategies
        detected_fields = detector.detect_all_strategies(
            image_content,
            LAYOUT_PROCESSOR_ID,
            FORM_PROCESSOR_ID
        )
        
        logger.info("=" * 80)
        logger.info(f"📊 FINAL RESULTS: {len(detected_fields)} unique fields detected")
        logger.info("=" * 80)
        
        if len(detected_fields) == 0:
            logger.error("❌ NO FIELDS DETECTED! This needs improvement.")
            return False
        
        # Print detailed summary
        for i, field in enumerate(detected_fields, 1):
            logger.info(f"{i}. '{field.label}'")
            logger.info(f"   Box: {field.box}")
            logger.info(f"   Confidence: {field.confidence:.2f}")
            logger.info(f"   Method: {field.detection_method}")
            logger.info("")
        
        # Create annotated visualization
        img = Image.open(io.BytesIO(image_content))
        draw = ImageDraw.Draw(img)
        
        # Load font
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 16)
        except:
            font = ImageFont.load_default()
        
        # Draw bounding boxes and fill with test value
        image_width, image_height = img.size
        colors = ['red', 'blue', 'green', 'orange', 'purple', 'cyan']
        
        for i, field in enumerate(detected_fields):
            x1, y1, x2, y2 = field.box
            x1_px = x1 * image_width
            y1_px = y1 * image_height
            x2_px = x2 * image_width
            y2_px = y2 * image_height
            
            color = colors[i % len(colors)]
            
            # Draw bounding box
            draw.rectangle([x1_px, y1_px, x2_px, y2_px], outline=color, width=2)
            
            # Draw test value
            text_x = x1_px + 5
            text_y = y2_px - 5
            draw.text((text_x, text_y), TEST_VALUE, fill=color, font=font, anchor="lb")
            
            # Draw field label above box
            draw.text((x1_px, y1_px - 15), f"{i}. {field.label[:20]}", fill=color, font=font)
        
        # Save annotated output
        img.save(output_path)
        logger.info(f"💾 Saved annotated output to: {output_path}")
        logger.info(f"   Open this file to see the detected fields!")
        
        # Success criteria
        expected_fields = 12  # Membership form has 12 fields
        success_rate = len(detected_fields) / expected_fields * 100
        
        logger.info("=" * 80)
        logger.info(f"🎯 DETECTION RATE: {len(detected_fields)}/{expected_fields} = {success_rate:.1f}%")
        
        if success_rate >= 80:
            logger.info("✅ SUCCESS! Detection is working well!")
            return True
        elif success_rate >= 50:
            logger.warning("⚠️  PARTIAL SUCCESS - needs improvement")
            return False
        else:
            logger.error("❌ FAILED - detection needs major work")
            return False
            
    except Exception as e:
        logger.error(f"❌ TEST FAILED: {e}", exc_info=True)
        return False

def analyze_form_structure(image_path: str):
    """
    Deep analysis of form structure to understand what's happening.
    """
    logger.info("🔬 DEEP ANALYSIS MODE")
    logger.info("=" * 80)
    
    try:
        with open(image_path, 'rb') as f:
            image_content = f.read()
        
        # Open image to get dimensions
        img = Image.open(io.BytesIO(image_content))
        logger.info(f"📐 Image dimensions: {img.size[0]}x{img.size[1]} pixels")
        logger.info(f"📐 Image mode: {img.mode}")
        logger.info(f"📐 Image format: {img.format}")
        
        # Test each strategy individually with detailed output
        detector = AdvancedFormDetector(PROJECT_ID, LOCATION)
        
        logger.info("\n" + "=" * 80)
        logger.info("TESTING STRATEGY 1: LAYOUT PARSER")
        logger.info("=" * 80)
        fields1 = detector.detect_with_layout_parser(image_content, LAYOUT_PROCESSOR_ID)
        logger.info(f"Result: {len(fields1)} fields")
        for field in fields1:
            logger.info(f"  - {field.label} @ {field.box}")
        
        logger.info("\n" + "=" * 80)
        logger.info("TESTING STRATEGY 2: OCR + BOX DETECTION")
        logger.info("=" * 80)
        fields2 = detector.detect_with_ocr_and_boxes(image_content)
        logger.info(f"Result: {len(fields2)} fields")
        for field in fields2:
            logger.info(f"  - {field.label} @ {field.box}")
        
        logger.info("\n" + "=" * 80)
        logger.info("TESTING STRATEGY 3: FORM PARSER")
        logger.info("=" * 80)
        fields3 = detector.detect_with_form_parser(image_content, FORM_PROCESSOR_ID)
        logger.info(f"Result: {len(fields3)} fields")
        for field in fields3:
            logger.info(f"  - {field.label} @ {field.box}")
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)

if __name__ == "__main__":
    print("\n" + "🚀 AUTOMATED FORM DETECTION TEST" + "\n")
    
    # Test with the membership form
    test_image = "f6cebb05-d1d5-4fec-ba3f-fc976d0a516b (1).png"  # The WEBP image you uploaded
    
    if len(sys.argv) > 1:
        test_image = sys.argv[1]
    
    print(f"Testing with: {test_image}\n")
    
    # Run deep analysis first
    analyze_form_structure(test_image)
    
    print("\n" + "=" * 80 + "\n")
    
    # Run main test
    success = test_form_detection(test_image)
    
    print("\n" + "=" * 80)
    if success:
        print("✅ TEST PASSED - Form detection is working!")
    else:
        print("❌ TEST FAILED - Need to improve detection")
    print("=" * 80 + "\n")


