#!/usr/bin/env python3
"""
Create a test membership form for automated testing.
"""

from PIL import Image, ImageDraw, ImageFont
import os

def create_membership_form():
    """Create a realistic membership application form for testing."""
    
    # Create image
    width, height = 640, 830
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)
    
    # Colors
    header_bg = (52, 73, 123)  # Navy blue
    text_color = (0, 0, 0)
    field_border = (100, 100, 100)
    
    # Load font
    try:
        title_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 36)
        section_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 16)
        label_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 12)
    except:
        title_font = ImageFont.load_default()
        section_font = ImageFont.load_default()
        label_font = ImageFont.load_default()
    
    # Header
    draw.rectangle([0, 0, width, 130], fill=header_bg)
    draw.text((50, 40), "MEMBERSHIP", fill='white', font=title_font)
    draw.text((50, 90), "APPLICATION FORM", fill='white', font=section_font)
    
    # Company logo area
    draw.text((width - 150, 50), "ALPHA CO.", fill='white', font=section_font)
    
    y = 170
    
    # Section 1: NAME OF APPLICANT
    draw.text((50, y), "NAME OF APPLICANT", fill=text_color, font=section_font)
    y += 30
    
    # First Name
    draw.text((50, y), "First Name", fill=text_color, font=label_font)
    draw.rectangle([50, y+20, 300, y+50], outline=field_border, width=2)
    
    # Last Name
    draw.text((340, y), "Last Name", fill=text_color, font=label_font)
    draw.rectangle([340, y+20, 590, y+50], outline=field_border, width=2)
    
    y += 70
    
    # Section 2: MAILING ADDRESS & CONTACT
    draw.text((50, y), "MAILING ADDRESS", fill=text_color, font=section_font)
    draw.text((340, y), "CONTACT", fill=text_color, font=section_font)
    y += 30
    
    # Street Address
    draw.text((50, y), "Street Address", fill=text_color, font=label_font)
    draw.rectangle([50, y+20, 300, y+50], outline=field_border, width=2)
    
    # Phone Number
    draw.text((340, y), "Phone Number", fill=text_color, font=label_font)
    draw.rectangle([340, y+20, 590, y+50], outline=field_border, width=2)
    
    y += 70
    
    # State/Province
    draw.text((50, y), "State/Province", fill=text_color, font=label_font)
    draw.rectangle([50, y+20, 300, y+50], outline=field_border, width=2)
    
    # Work Number
    draw.text((340, y), "Work Number", fill=text_color, font=label_font)
    draw.rectangle([340, y+20, 590, y+50], outline=field_border, width=2)
    
    y += 70
    
    # Postal Code
    draw.text((50, y), "Postal Code", fill=text_color, font=label_font)
    draw.rectangle([50, y+20, 300, y+50], outline=field_border, width=2)
    
    # Email Address
    draw.text((340, y), "Email Address", fill=text_color, font=label_font)
    draw.rectangle([340, y+20, 590, y+50], outline=field_border, width=2)
    
    y += 70
    
    # Section 3: EMERGENCY CONTACT
    draw.text((50, y), "EMERGENCY CONTACT INFORMATION", fill=text_color, font=section_font)
    y += 30
    
    # Emergency First Name
    draw.text((50, y), "First Name", fill=text_color, font=label_font)
    draw.rectangle([50, y+20, 300, y+50], outline=field_border, width=2)
    
    # Emergency Last Name
    draw.text((340, y), "Last Name", fill=text_color, font=label_font)
    draw.rectangle([340, y+20, 590, y+50], outline=field_border, width=2)
    
    y += 70
    
    # Relationship
    draw.text((50, y), "Relationship", fill=text_color, font=label_font)
    draw.rectangle([50, y+20, 300, y+50], outline=field_border, width=2)
    
    # Emergency Phone
    draw.text((340, y), "Phone Number", fill=text_color, font=label_font)
    draw.rectangle([340, y+20, 590, y+50], outline=field_border, width=2)
    
    # Save
    img.save('test_membership_form.png')
    print("✅ Created test_membership_form.png")
    print(f"   Size: {width}x{height}")
    print("   12 form fields created")

if __name__ == "__main__":
    create_membership_form()


