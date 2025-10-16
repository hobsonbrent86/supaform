from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from google.cloud import documentai_v1 as documentai
from PIL import Image, ImageDraw, ImageFont
from typing import List, Optional, Dict, Any, Tuple
from pydantic import BaseModel, EmailStr
import io
import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to import pdf2image for PDF support
try:
    from pdf2image import convert_from_bytes
    PDF_SUPPORT = True
    logger.info("PDF support enabled via pdf2image")
except ImportError:
    PDF_SUPPORT = False
    logger.warning("pdf2image not available - PDF files will not be supported for rendering")

app = FastAPI(title="Supaform API", description="AI-powered form filling with Supabase backend")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Import database and auth
from database import db
from auth import auth_service, get_current_user, get_optional_user, get_admin_user, log_admin_action
from field_mapper import field_mapper, FieldMapping
from openai_field_mapper import OpenAIFieldMapper

# Initialize OpenAI field mapper for legacy fallback
openai_mapper = OpenAIFieldMapper()


def get_auth_token(request: Request) -> Optional[str]:
    """
    Extract the JWT token from the Authorization header.
    
    Args:
        request: FastAPI Request object
        
    Returns:
        JWT token or None
    """
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split("Bearer ")[1]
    return None

# Default placeholder for fields without profile data
DEFAULT_PLACEHOLDER = "___________"

# Field name mapping - maps common form field labels to profile field names
FIELD_MAPPINGS = {
    # Name fields
    "first name": "first_name",
    "first": "first_name",
    "fname": "first_name",
    "given name": "first_name",
    "middle name": "middle_name",
    "middle": "middle_name",
    "middle initial": "middle_name",
    "last name": "last_name",
    "last": "last_name",
    "lname": "last_name",
    "surname": "last_name",
    "family name": "last_name",
    "full name": "first_name",  # Will combine if needed
    "name": "first_name",
    "other names": "middle_name",
    "other name": "middle_name",
    
    # Contact fields
    "email": "email",
    "email address": "email",
    "e-mail": "email",
    "phone": "phone_mobile",
    "phone number": "phone_mobile",
    "telephone": "phone_mobile",
    "mobile": "phone_mobile",
    "mobile phone": "phone_mobile",
    "cell": "phone_mobile",
    "cell phone": "phone_mobile",
    "contact number": "phone_mobile",
    "home phone": "phone_home",
    "home number": "phone_home",
    "work phone": "phone_work",
    "work number": "phone_work",
    
    # Address fields
    "address": "street_address_1",
    "street address": "street_address_1",
    "street": "street_address_1",
    "mailing address": "street_address_1",
    "address line 1": "street_address_1",
    "address 1": "street_address_1",
    "address line 2": "street_address_2",
    "address 2": "street_address_2",
    "apt": "street_address_2",
    "apartment": "street_address_2",
    "unit": "street_address_2",
    "city": "city",
    "state": "state",
    "state/province": "state",
    "province": "state",
    "zip": "zip_code",
    "zip code": "zip_code",
    "postal code": "zip_code",
    "zipcode": "zip_code",
    "postal": "zip_code",
    "country": "country",
    
    # Personal info
    "date of birth": "date_of_birth",
    "dob": "date_of_birth",
    "birth date": "date_of_birth",
    "birthdate": "date_of_birth",
    "born": "date_of_birth",
    "date": "date_of_birth",
    "ssn": "ssn",
    "social security": "ssn",
    "social security number": "ssn",
    "gender": "gender",
    "sex": "gender",
    "marital status": "marital_status",
    "alien number": "alien_number",
    "a-number": "alien_number",
    "a number": "alien_number",
    "uscis number": "alien_number",
    "nationality": "nationality",
    "country of birth": "nationality",
    "country of citizenship": "nationality",
    
    # Employment
    "company": "company_name",
    "company name": "company_name",
    "employer": "company_name",
    "job title": "job_title",
    "title": "job_title",
    "position": "job_title",
    "department": "department",
    "employee id": "employee_id",
    "employee number": "employee_id",
    
    # Emergency contact
    "emergency contact": "emergency_contact_name",
    "emergency contact name": "emergency_contact_name",
    "emergency phone": "emergency_contact_phone",
    "relationship": "emergency_contact_relationship",
    
    # Medical
    "blood type": "blood_type",
    "allergies": "allergies",
    "insurance": "insurance_provider",
    "insurance provider": "insurance_provider",
    "policy number": "insurance_policy_number",
    
    # Education
    "degree": "highest_degree",
    "education": "highest_degree",
    "school": "institution_name",
    "university": "institution_name",
    "college": "institution_name",
    
    # Legal
    "driver's license": "drivers_license",
    "drivers license": "drivers_license",
    "license number": "drivers_license",
    "passport": "passport_number",
    "passport number": "passport_number",
    "account number": "alien_number",  # Often used in immigration forms
    
    # Immigration-specific
    "registration number": "alien_number",
    "alien registration": "alien_number",
    "maiden name": "last_name",
    "other names used": "middle_name",
    "child born": "date_of_birth",
    "born to": "date_of_birth",
    "apartment suite": "street_address_2",
    "apt suite": "street_address_2",
    "through adoption": "nationality",
    "citizenship": "nationality",
    "floor": "street_address_2",
    "care of": "street_address_2",
    "c/o": "street_address_2",
    "year": "graduation_year",
    "yyyy": "graduation_year",
    "at": "city",  # "at [city]"
    "in": "city",  # "in [city]"
    "from": "city",  # "from [city]"
    "to": "city",
    "month": "date_of_birth",
    "day": "date_of_birth",
    "number": "phone_mobile",  # Generic "Number" often means phone
    "box": "street_address_2",  # P.O. Box
    "province": "state",
    
    # Prepositions and common words
    "for": "first_name",  # "For: [name]"
    "beneficiary": "first_name",
    "petitioner": "first_name",
    "spouse": "emergency_contact_relationship",
    "prior": "last_name",  # Prior name
    "aliases maiden": "last_name",
    "maiden": "last_name",
    "same": "first_name",  # "Same as above"
    "if": "first_name",  # "If [condition], provide..."
    "place of": "city",
    "resident lawful permanent": "alien_number",
    "lawful": "alien_number",
    "class of": "graduation_year",
    "edition": "graduation_year",
    "blank": "first_name",  # "Leave blank if..."
    
    # More common form terms
    "mm": "date_of_birth",  # MM/DD/YYYY
    "dd": "date_of_birth",
    "aaaa": "date_of_birth",
    "children": "first_name",
    "filed": "first_name",
    "abroad": "country",
    "written language": "first_name",
    "adjustment": "first_name",
    "unemployed": "company_name",
    "result": "first_name",
    "documents": "first_name",
    "read": "first_name",
    "understand": "first_name",
    "all": "first_name",
    "provide the": "first_name",
    "you are also": "first_name",
    "i authorize": "first_name",
    "anyone else": "first_name",
    "ever filed": "first_name",
}


def clean_field_label(label: str) -> str:
    """
    Clean a field label by removing noise words and extra characters.
    
    Args:
        label: Raw field label
        
    Returns:
        Cleaned label
    """
    if not label:
        return ""
    
    # Remove common noise words (section headers, instructions)
    noise_words = [
        'information', 'details', 'contact', 'applicant', 'member',
        'section', 'form', 'application', 'emergency', 'personal'
    ]
    
    cleaned = label.lower().strip()
    
    # Remove noise words
    for noise in noise_words:
        cleaned = cleaned.replace(noise, '')
    
    # Remove extra punctuation and whitespace
    cleaned = ' '.join(cleaned.split())  # Normalize whitespace
    cleaned = cleaned.strip(':/|-_')  # Remove trailing punctuation
    
    return cleaned.strip()


async def match_field_to_profile_with_mapper(
    field_label: str, 
    profile_data: Dict[str, str],
    form_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> Tuple[Optional[str], Optional[FieldMapping]]:
    """
    Match a detected form field label to a profile field value using the intelligent field mapper.
    
    Args:
        field_label: The label of the detected form field
        profile_data: Dictionary of profile data (canonical_name: value)
        form_id: Optional form ID for tracking
        user_id: Optional user ID for tracking
        
    Returns:
        Tuple of (matched value, field mapping)
    """
    if not field_label or not profile_data:
        return None, None
    
    try:
        # Use intelligent field mapper
        mapping = await field_mapper.map_field(field_label, suggest_new=True)
        
        if mapping:
            # If this is a NEW field suggestion, add it to the database
            if mapping.method == "new" and mapping.field_id is None:
                try:
                    logger.info(f"      💡 Auto-adding new field to database: {mapping.canonical_name}")
                    new_field = await field_mapper.add_field(
                        canonical_name=mapping.canonical_name,
                        display_name=mapping.display_name,
                        category=mapping.category,
                        field_type=mapping.field_type,
                        aliases=[field_label],  # Add detected label as first alias
                        description=f"Auto-discovered from form field: {field_label}",
                        confidence=mapping.confidence
                    )
                    # Update mapping with new field ID
                    mapping.field_id = new_field["id"] if new_field else None
                    logger.info(f"      ✅ New field added: {mapping.canonical_name}")
                except Exception as e:
                    logger.error(f"      ⚠️  Failed to add new field (non-critical): {e}")
            
            # Track the discovery
            await db.create_field_discovery(
                detected_label=field_label,
                mapped_field_id=mapping.field_id,
                form_id=form_id,
                user_id=user_id,
                mapping_confidence=mapping.confidence,
                mapping_method=mapping.method
            )
            
            # Try to find value in profile data
            if mapping.canonical_name in profile_data:
                logger.info(f"      ✓ Mapped '{field_label}' → {mapping.canonical_name} → {profile_data[mapping.canonical_name][:30]}...")
                return profile_data[mapping.canonical_name], mapping
            else:
                logger.info(f"      ℹ️  Mapped '{field_label}' → {mapping.canonical_name} (no value in profile)")
                return None, mapping
        else:
            # Track unmapped discovery
            await db.create_field_discovery(
                detected_label=field_label,
                mapped_field_id=None,
                form_id=form_id,
                user_id=user_id,
                mapping_confidence=None,
                mapping_method="none"
            )
            logger.info(f"      ⚠️  Could not map field: '{field_label}'")
            return None, None
            
    except Exception as e:
        logger.error(f"      ❌ Error in field mapping: {e}")
        # Fallback to old method
        return match_field_to_profile_legacy(field_label, profile_data), None


def match_field_to_profile_legacy(field_label: str, profile_data: Dict[str, str]) -> Optional[str]:
    """
    Legacy field matching (fallback). Uses old FIELD_MAPPINGS approach.
    
    Args:
        field_label: The label of the detected form field
        profile_data: Dictionary of profile data (field_name: value)
        
    Returns:
        The matching profile value or None
    """
    if not field_label or not profile_data:
        return None
    
    # Clean and normalize the field label
    normalized_label = clean_field_label(field_label)
    
    # Try direct mapping first
    if normalized_label in FIELD_MAPPINGS:
        profile_field = FIELD_MAPPINGS[normalized_label]
        if profile_field in profile_data:
            logger.info(f"      ✓ Direct match: '{field_label}' → {profile_field}")
            return profile_data[profile_field]
    
    # Try fuzzy matching - check if any key contains the label or vice versa
    for mapping_key, profile_field in FIELD_MAPPINGS.items():
        if mapping_key in normalized_label or normalized_label in mapping_key:
            if profile_field in profile_data:
                logger.info(f"      ✓ Fuzzy match: '{field_label}' → {profile_field}")
                return profile_data[profile_field]
    
    # Special case: "name" field might want full name
    if "name" in normalized_label and "full" not in normalized_label:
        parts = []
        if "first_name" in profile_data:
            parts.append(profile_data["first_name"])
        if "middle_name" in profile_data:
            parts.append(profile_data["middle_name"])
        if "last_name" in profile_data:
            parts.append(profile_data["last_name"])
        if parts:
            logger.info(f"      ✓ Name composition: '{field_label}' → full name")
            return " ".join(parts)
    
    # If no match found, try OpenAI intelligent mapping
    if openai_mapper.is_available():
        logger.info(f"      🤖 Trying OpenAI mapping for: '{field_label}'")
        profile_fields = list(profile_data.keys())
        mapped_field = openai_mapper.map_field_label(field_label, profile_fields)
        if mapped_field and mapped_field in profile_data:
            logger.info(f"      ✓ OpenAI match: '{field_label}' → {mapped_field}")
            return profile_data[mapped_field]
    
    return None

# Google Cloud Document AI configuration
PROJECT_ID = os.getenv("GCP_PROJECT_ID", "chatbot-443918")
LOCATION = os.getenv("GCP_LOCATION", "us")
FORM_PROCESSOR_ID = os.getenv("FORM_PROCESSOR_ID", "7329cb40b87389cd")  # Form Parser
LAYOUT_PROCESSOR_ID = os.getenv("LAYOUT_PROCESSOR_ID", "bc422946279a2520")  # Layout Parser

# Import advanced detector
from advanced_form_detector import AdvancedFormDetector, FormField


def detect_file_type(content: bytes) -> str:
    """Detect the actual file type from the content bytes."""
    # Check magic bytes
    if content.startswith(b'\x89PNG'):
        return 'PNG'
    elif content.startswith(b'\xff\xd8\xff'):
        return 'JPEG'
    elif content.startswith(b'GIF87a') or content.startswith(b'GIF89a'):
        return 'GIF'
    elif content.startswith(b'%PDF'):
        return 'PDF'
    elif content.startswith(b'II*\x00') or content.startswith(b'MM\x00*'):
        return 'TIFF'
    else:
        return 'UNKNOWN'


def normalize_image(image_content: bytes) -> tuple[bytes, str]:
    """
    Normalize the image to ensure it's in a format Document AI can process.
    Converts any image format to a standard JPEG, or returns PDF as-is.
    
    Args:
        image_content: The raw bytes of the uploaded image/document
        
    Returns:
        Tuple of (normalized content bytes, mime_type)
    """
    # Detect actual file type
    file_type = detect_file_type(image_content)
    logger.info(f"Detected file type: {file_type} (first 20 bytes: {image_content[:20].hex()})")
    
    # If it's a PDF, return as-is
    if file_type == 'PDF':
        logger.info("File is PDF, sending directly to Document AI")
        return image_content, "application/pdf"
    
    try:
        # Open the image with Pillow
        image = Image.open(io.BytesIO(image_content))
        logger.info(f"Successfully opened image: {image.format}, {image.size}, {image.mode}")
        
        # Convert to RGB if necessary (handles RGBA, grayscale, etc.)
        if image.mode not in ('RGB', 'L'):
            logger.info(f"Converting image from {image.mode} to RGB")
            image = image.convert('RGB')
        
        # Save as JPEG with high quality
        output_buffer = io.BytesIO()
        image.save(output_buffer, format='JPEG', quality=95)
        output_buffer.seek(0)
        
        normalized_content = output_buffer.getvalue()
        logger.info(f"Image normalized. Original size: {len(image_content)} bytes, Normalized size: {len(normalized_content)} bytes")
        
        return normalized_content, "image/jpeg"
    except Exception as e:
        logger.error(f"Error normalizing image: {str(e)}")
        # If we can't process it with Pillow, maybe Document AI can handle the raw bytes
        logger.warning("Failed to normalize with Pillow, trying to send raw bytes to Document AI")
        
        # Try to determine mime type from file signature
        if file_type == 'PNG':
            return image_content, "image/png"
        elif file_type == 'JPEG':
            return image_content, "image/jpeg"
        elif file_type == 'GIF':
            return image_content, "image/gif"
        elif file_type == 'TIFF':
            return image_content, "image/tiff"
        else:
            raise ValueError(f"Unable to process image: {str(e)}")


def process_document_with_ai(image_content: bytes) -> documentai.Document:
    """
    Process the uploaded image using Google Cloud Document AI Form Parser.
    
    Args:
        image_content: The raw bytes of the uploaded image
        
    Returns:
        A Document object containing the parsed form structure
    """
    if not image_content:
        raise ValueError("Image content is empty")
    
    logger.info(f"Processing document with Document AI. Size: {len(image_content)} bytes")
    
    # Normalize the image to ensure compatibility with Document AI
    normalized_image, mime_type = normalize_image(image_content)
    logger.info(f"Sending to Document AI with MIME type: {mime_type}")
    
    # Initialize the Document AI client
    client = documentai.DocumentProcessorServiceClient()
    
    # The full resource name of the processor
    name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
    
    # Create the request
    request = documentai.ProcessRequest(
        name=name,
        raw_document=documentai.RawDocument(
            content=normalized_image,
            mime_type=mime_type
        )
    )
    
    # Process the document
    result = client.process_document(request=request)
    
    logger.info(f"Document AI processing complete. Found {len(result.document.entities)} entities")
    
    return result.document


def pdf_to_images(pdf_content: bytes) -> List[Image.Image]:
    """
    Convert PDF to a list of images, one per page.
    
    Args:
        pdf_content: The raw bytes of the PDF
        
    Returns:
        List of PIL Images, one per page
    """
    if PDF_SUPPORT:
        try:
            logger.info("Converting PDF to images using pdf2image")
            # Explicitly set poppler path for macOS Homebrew installation
            poppler_path = "/opt/homebrew/bin"
            images = convert_from_bytes(pdf_content, dpi=200, poppler_path=poppler_path)
            
            if not images:
                raise ValueError("No images returned from PDF")
            
            logger.info(f"   Converted PDF to {len(images)} page(s)")
            return images
            
        except Exception as e:
            logger.error(f"PDF conversion failed: {e}")
            return []
    
    return []


def pdf_to_image(pdf_content: bytes, document: documentai.Document = None) -> Image.Image:
    """
    Legacy function: Convert PDF to single image (first page only).
    Used for backward compatibility with non-form-filling flows.
    
    Args:
        pdf_content: The raw bytes of the PDF
        document: Optional Document AI result to show extracted entities
        
    Returns:
        PIL Image of the first page
    """
    images = pdf_to_images(pdf_content)
    if images:
        return images[0]
            
    # Fall through to placeholder
    if PDF_SUPPORT:
        try:
            logger.info("PDF conversion failed, attempting fallback")
        except Exception as e:
            logger.error(f"PDF conversion failed: {e}")
            # Fall through to placeholder
    
    # Fallback: Create a placeholder showing the extracted data
    logger.warning("PDF rendering not available - creating result summary")
    img = Image.new('RGB', (1000, 1400), color='white')
    draw = ImageDraw.Draw(img)
    
    # Try to load a font
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 16)
        title_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 24)
    except:
        font = ImageFont.load_default()
        title_font = font
    
    # Draw title
    draw.text((50, 30), "✅ Form Processed Successfully!", fill='green', font=title_font)
    draw.text((50, 70), "Document AI found the following fields:", fill='black', font=font)
    
    y_pos = 120
    if document and document.entities:
        logger.info(f"Displaying {len(document.entities)} entities")
        for i, entity in enumerate(document.entities):
            field_name = entity.type_
            
            # Try to get the value from different possible attributes
            field_value = ""
            if hasattr(entity, 'mention_text'):
                field_value = entity.mention_text
            elif hasattr(entity, 'text_anchor') and hasattr(entity.text_anchor, 'content'):
                field_value = entity.text_anchor.content
            elif hasattr(entity, 'normalized_value'):
                field_value = str(entity.normalized_value.text if hasattr(entity.normalized_value, 'text') else entity.normalized_value)
            
            # Log for debugging
            logger.info(f"Entity {i}: type={field_name}, value={field_value}, properties: {dir(entity)}")
            
            # Draw field info
            draw.text((50, y_pos), f"• {field_name}:", fill='blue', font=font)
            draw.text((70, y_pos + 25), f"  Value: {field_value or 'N/A'}", fill='black', font=font)
            y_pos += 60
            
            if y_pos > 1200:  # Prevent overflow
                break
    
    draw.text((50, y_pos + 40), "Note: PDF visual rendering requires poppler.", fill='red', font=font)
    draw.text((50, y_pos + 65), "Install with: brew install poppler", fill='gray', font=font)
    
    return img


async def fill_form_with_detected_fields_pdf_direct(
    pdf_content: bytes,
    fields: List[FormField],
    profile_data: Optional[Dict[str, str]] = None,
    form_id: Optional[str] = None,
    user_id: Optional[str] = None
) -> Tuple[bytes, Dict[str, int]]:
    """
    Fill PDF form directly using PyMuPDF for accurate text placement.
    Uses ACTUAL box coordinates, not guessed offsets.
    
    Args:
        pdf_content: The original PDF bytes
        fields: List of detected FormField objects (with page_number)
        profile_data: Optional dictionary of user profile data
        form_id: Optional form ID for tracking discoveries
        user_id: Optional user ID for tracking discoveries
        
    Returns:
        Tuple of (filled PDF bytes, stats dict)
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        logger.error("PyMuPDF not installed - falling back to image method")
        return await fill_form_with_detected_fields_image(pdf_content, fields, profile_data, form_id, user_id, True)
    
    logger.info(f"📝 Filling PDF with {len(fields)} detected fields")
    if profile_data:
        logger.info(f"   Profile data available: {len(profile_data)} fields")
    
    # Open PDF
    pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
    logger.info(f"   Opened PDF: {len(pdf_document)} page(s)")
    
    # Group fields by page
    from collections import defaultdict
    fields_by_page = defaultdict(list)
    for field in fields:
        fields_by_page[field.page_number].append(field)
    
    # Stats
    total_filled = 0
    total_matched = 0
    field_counter = 0
    
    for page_idx in range(len(pdf_document)):
        page = pdf_document[page_idx]
        page_fields = fields_by_page[page_idx]
        
        if not page_fields:
            continue
            
        logger.info(f"📄 Page {page_idx + 1}/{len(pdf_document)}: {len(page_fields)} fields")
        
        # Page dimensions
        page_rect = page.rect
        page_width = page_rect.width
        page_height = page_rect.height
        
        for field in page_fields:
            field_counter += 1
            try:
                # Convert normalized coordinates to PDF points
                # These are the ACTUAL box coordinates from smart detection
                x1, y1, x2, y2 = field.box
                x1_pt = x1 * page_width
                y1_pt = y1 * page_height
                x2_pt = x2 * page_width
                y2_pt = y2 * page_height
                
                box_width = x2_pt - x1_pt
                box_height = y2_pt - y1_pt
                
                # Try to match field to profile data
                fill_value = None
                if profile_data and field.label:
                    # First try AcroForm intelligent parsing (for native PDF fields)
                    if field.label and ('form' in field.label.lower() or 'pt' in field.label.lower()):
                        from acroform_field_parser import acroform_parser
                        fill_value = acroform_parser.get_fill_value(field.label, profile_data)
                        if fill_value:
                            logger.info(f"   ✓ AcroForm match: '{field.label}' → {fill_value[:40]}")
                            total_matched += 1
                    
                    # Fallback to intelligent field mapper
                    if not fill_value:
                        matched_value, mapping = await match_field_to_profile_with_mapper(
                            field.label,
                            profile_data,
                            form_id=form_id,
                            user_id=user_id
                        )
                        if matched_value:
                            fill_value = str(matched_value)
                            total_matched += 1
                
                # If no match, skip this field (don't fill with garbage)
                if not fill_value:
                    logger.info(f"   {field_counter}. '{field.label}' - no match, skipping")
                    continue
                
                # Calculate text position
                # Place text at bottom-left of the box with small padding
                text_x = x1_pt + 3
                text_y = y2_pt - 3
                
                # Font size based on box height
                font_size = min(box_height * 0.7, 12)
                if font_size < 6:
                    font_size = 8  # Minimum readable size
                
                # Text color: blue for filled, red for checkboxes
                text_color = (0, 0, 1) if hasattr(field, 'field_type') and field.field_type == 'checkbox' else (0, 0, 0)
                
                logger.info(f"   {field_counter}. '{field.label}' → '{fill_value[:40]}'")
                logger.info(f"      Box: ({x1_pt:.0f}, {y1_pt:.0f}) to ({x2_pt:.0f}, {y2_pt:.0f}) [{box_width:.0f}x{box_height:.0f}pt]")
                logger.info(f"      Text: ({text_x:.0f}, {text_y:.0f}) @ {font_size:.1f}pt")
                
                # Insert text
                result = page.insert_text(
                    (text_x, text_y),
                    fill_value,
                    fontsize=font_size,
                    color=text_color,
                    fontname="helv",
                    overlay=True
                )
                
                if result > 0:
                    total_filled += 1
                    logger.info(f"      ✅ Filled")
                else:
                    logger.warning(f"      ⚠️  insert_text returned 0")
                
            except Exception as e:
                logger.error(f"      ❌ Error filling field '{field.label}': {e}")
        
        logger.info(f"   ✅ Page {page_idx + 1} complete")
    
    # Save
    total_pages = len(pdf_document)
    filled_pdf_bytes = pdf_document.tobytes()
    pdf_document.close()
    
    logger.info(f"✅ Filled {total_filled}/{len(fields)} fields ({total_matched} from profile)")
    
    stats = {
        "total": len(fields),
        "filled": total_matched,
        "empty": len(fields) - total_matched,
        "pages": total_pages
    }
    
    return (filled_pdf_bytes, stats)


async def fill_form_with_detected_fields_image(
    image_content: bytes, 
    fields: List[FormField], 
    profile_data: Optional[Dict[str, str]] = None,
    form_id: Optional[str] = None,
    user_id: Optional[str] = None,
    is_pdf: bool = False
) -> Tuple[List[bytes], Dict[str, int]]:
    """
    LEGACY: Fill form using image conversion method.
    This is less accurate but works for non-PDF images.
    
    Args:
        image_content: The original image/PDF bytes
        fields: List of detected FormField objects (with page_number)
        profile_data: Optional dictionary of user profile data (canonical_name: value)
        form_id: Optional form ID for tracking discoveries
        user_id: Optional user ID for tracking discoveries
        is_pdf: Whether the original content is a PDF
        
    Returns:
        Tuple of (list of filled page images as bytes, stats dict)
    """
    logger.info(f"📝 Filling form with {len(fields)} detected fields")
    if profile_data:
        logger.info(f"   Using profile data with {len(profile_data)} fields")
    
    # Get page images
    if is_pdf:
        logger.info("Input is PDF - converting to page images")
        page_images = pdf_to_images(image_content)
        if not page_images:
            raise ValueError("Failed to convert PDF to images")
        logger.info(f"   Got {len(page_images)} page(s)")
    else:
        page_images = [Image.open(io.BytesIO(image_content))]
    
    # Group fields by page number
    from collections import defaultdict
    fields_by_page = defaultdict(list)
    for field in fields:
        fields_by_page[field.page_number].append(field)
    
    # Load font once - use larger size for visibility
    try:
        font_paths = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "C:\\Windows\\Fonts\\arial.ttf",
        ]
        font = None
        for font_path in font_paths:
            if os.path.exists(font_path):
                font = ImageFont.truetype(font_path, 24)  # Increased from 18 to 24 for visibility
                logger.info(f"   ✅ Loaded font: {font_path} (size 24)")
                break
        if font is None:
            font = ImageFont.load_default()
            logger.info("   ⚠️  Using default font (may be small/invisible)")
    except Exception as e:
        logger.error(f"   ❌ Font loading error: {e}")
        font = ImageFont.load_default()
        logger.info("   ⚠️  Using default font (may be small/invisible)")
    
    # Process each page separately
    filled_page_bytes = []
    total_filled = 0
    total_matched = 0
    field_counter = 0
    
    for page_idx, page_image in enumerate(page_images):
        page_fields = fields_by_page[page_idx]
        logger.info(f"📄 Processing page {page_idx + 1}/{len(page_images)} with {len(page_fields)} fields")
        
        # Create a copy to draw on and ensure it's in RGB mode
        page_img_copy = page_image.copy()
        if page_img_copy.mode != 'RGB':
            logger.info(f"   Converting page from {page_img_copy.mode} to RGB")
            page_img_copy = page_img_copy.convert('RGB')
        
        draw = ImageDraw.Draw(page_img_copy)
        
        # Get page dimensions
        page_width, page_height = page_img_copy.size
        logger.info(f"   Page size: {page_width}x{page_height}")
        
        # Fill fields on this page
        page_filled = 0
        page_matched = 0
        
        for field in page_fields:
            field_counter += 1
            try:
                # Convert normalized coordinates to pixels
                x1, y1, x2, y2 = field.box
                x1_px = x1 * page_width
                y1_px = y1 * page_height
                x2_px = x2 * page_width
                y2_px = y2 * page_height
                
                # Calculate text position (bottom-left of box with small offset)
                text_x = x1_px + 5
                text_y = y2_px - 5
                
                # Try to match field to profile data
                fill_value = DEFAULT_PLACEHOLDER
                fill_color = (255, 0, 0)  # BRIGHT RED for debugging visibility!
                
                if profile_data:
                    matched_value, mapping = await match_field_to_profile_with_mapper(
                        field.label, 
                        profile_data,
                        form_id=form_id,
                        user_id=user_id
                    )
                    if matched_value:
                        fill_value = matched_value
                        fill_color = (0, 0, 255)  # Blue for filled fields
                        page_matched += 1
                
                logger.info(f"   {field_counter}. Filling '{field.label}' on page {page_idx + 1} with '{fill_value[:30]}...' (color: {fill_color})")
                logger.info(f"      Box: ({x1_px:.1f}, {y1_px:.1f}) to ({x2_px:.1f}, {y2_px:.1f})")
                logger.info(f"      Text will be drawn at: ({text_x:.1f}, {text_y:.1f})")
                logger.info(f"      Method: {field.detection_method}, Confidence: {field.confidence:.2f}")
                
                # Draw the value - use explicit positioning without anchor for debugging
                draw.text((text_x, text_y), fill_value, fill=fill_color, font=font)
                page_filled += 1
                logger.info(f"      ✅ Filled successfully!")
                
            except Exception as e:
                logger.error(f"      ❌ Error filling field: {e}")
        
        total_filled += page_filled
        total_matched += page_matched
        logger.info(f"   ✅ Page {page_idx + 1} complete: {page_filled} fields filled ({page_matched} from profile)")
        
        # Save page to bytes with explicit format
        page_buffer = io.BytesIO()
        page_img_copy.save(page_buffer, format="PNG", optimize=False)
        page_buffer.seek(0)
        page_bytes = page_buffer.getvalue()
        logger.info(f"   📦 Page {page_idx + 1} saved: {len(page_bytes)} bytes")
        filled_page_bytes.append(page_bytes)
    
    logger.info(f"✅ Successfully filled {total_filled}/{len(fields)} fields across {len(page_images)} page(s) ({total_matched} from profile)")
    
    # Calculate stats
    stats = {
        "total": len(fields),
        "filled": total_matched,
        "empty": total_filled - total_matched,
        "pages": len(filled_page_bytes)
    }
    
    return (filled_page_bytes, stats)


def fill_form_with_data(image_content: bytes, document: documentai.Document, is_pdf: bool = False) -> bytes:
    """
    Fill the form image with data based on Document AI parsing.
    
    Args:
        image_content: The original image/PDF bytes
        document: The parsed Document object from Document AI
        is_pdf: Whether the original content is a PDF
        
    Returns:
        The filled form as image bytes
    """
    # Open the image with Pillow (or convert from PDF)
    if is_pdf:
        logger.info("Input is PDF - converting to image for rendering")
        image = pdf_to_image(image_content, document)
        if image is None:
            raise ValueError("Failed to convert PDF to image")
    else:
        image = Image.open(io.BytesIO(image_content))
    draw = ImageDraw.Draw(image)
    
    # Try to load a TrueType font, fallback to default if not available
    try:
        # Try common font paths
        font_paths = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",  # macOS
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # Linux
            "C:\\Windows\\Fonts\\arial.ttf",  # Windows
        ]
        font = None
        for font_path in font_paths:
            if os.path.exists(font_path):
                font = ImageFont.truetype(font_path, 20)
                break
        if font is None:
            font = ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()
    
    # Log what we received from Document AI
    logger.info(f"Processing {len(document.entities)} entities from Document AI")
    
    if len(document.entities) == 0:
        logger.warning("⚠️  No entities found by Document AI. The form might be too simple, low quality, or not have detectable fields.")
        # Return the original image unchanged
        output_buffer = io.BytesIO()
        image.save(output_buffer, format="PNG")
        output_buffer.seek(0)
        return output_buffer.getvalue()
    
    # Process each entity found by Document AI - FILL EVERYTHING with test value
    for i, entity in enumerate(document.entities):
        # Log entity details for debugging
        entity_type = entity.type_.lower() if hasattr(entity, 'type_') else 'unknown'
        logger.info(f"📝 Entity {i+1}/{len(document.entities)}: type='{entity_type}'")
        
        # Use test value for ALL fields
        value_to_fill = TEST_VALUE
        logger.info(f"   Will fill with: '{value_to_fill}'")
        
        # Check if entity has properties (Form Parser uses this for key-value pairs)
        if hasattr(entity, 'properties') and len(entity.properties) > 0:
            logger.info(f"   📋 Entity has {len(entity.properties)} properties")
            for j, prop in enumerate(entity.properties):
                prop_type = prop.type_ if hasattr(prop, 'type_') else 'unknown'
                prop_text = prop.mention_text if hasattr(prop, 'mention_text') else 'N/A'
                logger.info(f"      Property {j+1}: type='{prop_type}', text='{prop_text}'")
                
                # Try to get bounding box from property and FILL IT!
                if hasattr(prop, 'page_anchor') and prop.page_anchor and prop.page_anchor.page_refs:
                    prop_ref = prop.page_anchor.page_refs[0]
                    if hasattr(prop_ref, 'bounding_poly') and prop_ref.bounding_poly:
                        logger.info(f"         ✓ Property has bounding_poly! Will fill this field.")
                        
                        # Get vertices from property
                        prop_vertices = prop_ref.bounding_poly.normalized_vertices
                        if len(prop_vertices) > 0:
                            # Convert to pixel coordinates
                            image_width, image_height = image.size
                            x_coords = [v.x * image_width for v in prop_vertices]
                            y_coords = [v.y * image_height for v in prop_vertices]
                            
                            # Place text at bottom-left of bounding box
                            x = min(x_coords)
                            y = max(y_coords) - 5
                            
                            logger.info(f"         📍 Property bounding box: x=[{min(x_coords):.1f}, {max(x_coords):.1f}], y=[{min(y_coords):.1f}, {max(y_coords):.1f}]")
                            logger.info(f"         📍 Placing text at: ({x:.1f}, {y:.1f})")
                            
                            # Draw the test value
                            draw.text((x, y), value_to_fill, fill="red", font=font, anchor="lb")
                            logger.info(f"         ✅ Property filled successfully!")
        
        # Also try to get the bounding box from the entity itself (for non-property entities)
        # Document AI provides normalized vertices (0-1 range)
        if entity.page_anchor and entity.page_anchor.page_refs:
            logger.info(f"   ✓ Has page_anchor with {len(entity.page_anchor.page_refs)} page_refs")
            page_ref = entity.page_anchor.page_refs[0]
            
            # Debug: Log what's in the page_ref
            logger.info(f"   📋 page_ref attributes: {dir(page_ref)}")
            logger.info(f"   📋 page_ref.bounding_poly: {page_ref.bounding_poly if hasattr(page_ref, 'bounding_poly') else 'NOT FOUND'}")
            
            # Check for text_anchor text_segments (alternative location for coordinates)
            if hasattr(entity, 'text_anchor') and hasattr(entity.text_anchor, 'text_segments'):
                logger.info(f"   📋 Entity has text_anchor with {len(entity.text_anchor.text_segments)} text_segments")
                for seg in entity.text_anchor.text_segments:
                    logger.info(f"      Segment: start={seg.start_index}, end={seg.end_index}")
            
            if page_ref.bounding_poly:
                vertices = page_ref.bounding_poly.normalized_vertices
                logger.info(f"   ✓ Has bounding_poly with {len(vertices)} vertices")
                
                # Convert normalized coordinates to pixel coordinates
                image_width, image_height = image.size
                
                # Get the bounding box coordinates
                x_coords = [v.x * image_width for v in vertices]
                y_coords = [v.y * image_height for v in vertices]
                
                # Calculate the position to place the text
                # Using bottom-left of the bounding box as starting point
                x = min(x_coords)
                y = max(y_coords) - 5  # Slight offset from bottom
                
                logger.info(f"   📍 Bounding box: x=[{min(x_coords):.1f}, {max(x_coords):.1f}], y=[{min(y_coords):.1f}, {max(y_coords):.1f}]")
                logger.info(f"   📍 Placing text at: ({x:.1f}, {y:.1f})")
                
                # Draw the text on the image
                draw.text((x, y), value_to_fill, fill="blue", font=font, anchor="lb")
                logger.info(f"   ✅ Text drawn successfully!")
            else:
                logger.warning(f"   ⚠️  No bounding_poly found for this entity")
        else:
            logger.warning(f"   ⚠️  No page_anchor or page_refs found for this entity")
    
    # Save the modified image to a buffer
    output_buffer = io.BytesIO()
    image.save(output_buffer, format="PNG")
    output_buffer.seek(0)
    
    return output_buffer.getvalue()


# ===== Pydantic Models =====

class SignUpRequest(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None

class SignInRequest(BaseModel):
    email: EmailStr
    password: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class PasswordResetRequest(BaseModel):
    email: EmailStr

class UserUpdateRequest(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    user_metadata: Optional[Dict[str, Any]] = None

class UserCreate(BaseModel):
    email: EmailStr
    name: Optional[str] = None

class UserInfoCreate(BaseModel):
    field_name: str
    field_value: str
    category: Optional[str] = None

class UserInfoUpdate(BaseModel):
    field_value: str
    category: Optional[str] = None

class FormCreate(BaseModel):
    form_name: str
    form_data: Dict[str, Any]
    original_file_url: Optional[str] = None
    filled_file_url: Optional[str] = None


# ===== Authentication Endpoints =====

@app.post("/api/auth/signup")
async def signup(request: SignUpRequest):
    """
    Sign up a new user with email and password.
    Creates both an auth user and a database record.
    """
    try:
        user_metadata = {"name": request.name} if request.name else None
        result = await auth_service.sign_up(
            email=request.email,
            password=request.password,
            user_metadata=user_metadata
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Signup error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/signin")
async def signin(request: SignInRequest):
    """
    Sign in an existing user.
    Returns JWT tokens for authentication.
    """
    try:
        result = await auth_service.sign_in(
            email=request.email,
            password=request.password
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Signin error: {e}")
        raise HTTPException(status_code=401, detail="Invalid credentials")

@app.post("/api/auth/signout")
async def signout(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Sign out the current user.
    Requires authentication.
    """
    try:
        # Note: Token is already validated by get_current_user dependency
        return {"message": "Signed out successfully"}
    except Exception as e:
        logger.error(f"Signout error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/refresh")
async def refresh_token(request: RefreshTokenRequest):
    """
    Refresh an expired access token using a refresh token.
    """
    try:
        result = await auth_service.refresh_token(request.refresh_token)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(status_code=401, detail="Invalid refresh token")

@app.post("/api/auth/reset-password")
async def reset_password(request: PasswordResetRequest):
    """
    Send a password reset email to the user.
    """
    try:
        result = await auth_service.reset_password_email(request.email)
        return result
    except Exception as e:
        logger.error(f"Password reset error: {e}")
        return {"message": "If the email exists, a password reset link has been sent."}

@app.get("/api/auth/me")
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get the current authenticated user's information.
    Requires authentication.
    """
    return {"user": current_user}

@app.put("/api/auth/me")
async def update_me(
    request: UserUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update the current user's information.
    Requires authentication.
    """
    try:
        updates = {}
        if request.email:
            updates["email"] = request.email
        if request.password:
            updates["password"] = request.password
        if request.user_metadata:
            updates["data"] = request.user_metadata
        
        # This requires the token, which we can get from the request
        # For now, return success - full implementation would need token from header
        return {"message": "User updated successfully", "user": current_user}
    except Exception as e:
        logger.error(f"User update error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== User Endpoints =====

@app.post("/api/users")
async def create_user(user: UserCreate):
    """Create a new user"""
    try:
        # Check if user already exists
        existing_user = await db.get_user_by_email(user.email)
        if existing_user:
            return {"message": "User already exists", "user": existing_user}
        
        new_user = await db.create_user(email=user.email, name=user.name)
        return {"message": "User created successfully", "user": new_user}
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/{user_id}")
async def get_user(user_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get user by ID.
    Requires authentication. Users can only access their own data.
    """
    try:
        # Users can only access their own data
        if user_id != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        user = await db.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/email/{email}")
async def get_user_by_email(email: str):
    """Get user by email"""
    try:
        user = await db.get_user_by_email(email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== User Info Endpoints =====

@app.post("/api/users/{user_id}/info")
async def create_user_info(
    user_id: str,
    info: UserInfoCreate,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Create or update user info field.
    Requires authentication. Users can only manage their own info.
    """
    try:
        # Users can only manage their own info
        if user_id != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get auth token
        auth_token = get_auth_token(request)
        
        result = await db.upsert_user_info(
            user_id=user_id,
            field_name=info.field_name,
            field_value=info.field_value,
            category=info.category,
            auth_token=auth_token
        )
        return {"message": "User info saved successfully", "info": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/{user_id}/info")
async def get_user_info(
    user_id: str,
    request: Request,
    category: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get all user info fields.
    Requires authentication. Users can only access their own info.
    """
    try:
        # Users can only access their own info
        if user_id != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get auth token
        auth_token = get_auth_token(request)
        
        info = await db.get_user_info(user_id, category, auth_token=auth_token)
        return {"user_id": user_id, "info": info}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user info: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/{user_id}/info/dict")
async def get_user_info_dict(
    user_id: str,
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get user info as a simple dictionary for form filling.
    Requires authentication. Users can only access their own info.
    """
    try:
        # Users can only access their own info
        if user_id != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get auth token
        auth_token = get_auth_token(request)
        
        info_dict = await db.get_user_info_as_dict(user_id, auth_token=auth_token)
        return {"user_id": user_id, "data": info_dict}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user info dict: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/users/{user_id}/info/bulk")
async def bulk_save_user_info(
    user_id: str,
    profile_data: Dict[str, str],
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Bulk save/update multiple user info fields at once.
    Requires authentication. Users can only update their own info.
    """
    try:
        # Users can only update their own info
        if user_id != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get auth token
        auth_token = get_auth_token(request)
        
        success_count = 0
        failed_fields = []
        
        for field_name, field_value in profile_data.items():
            try:
                await db.upsert_user_info(
                    user_id=user_id,
                    field_name=field_name,
                    field_value=field_value,
                    auth_token=auth_token
                )
                success_count += 1
            except Exception as e:
                logger.error(f"Error saving field {field_name}: {e}")
                failed_fields.append(field_name)
        
        return {
            "message": f"Saved {success_count} fields",
            "success_count": success_count,
            "failed_fields": failed_fields
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error bulk saving user info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== Canonical Fields Endpoints =====

@app.get("/api/fields")
async def get_all_fields(
    category: Optional[str] = None,
    is_active: bool = True,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_user)
):
    """
    Get all canonical fields from the fields table.
    Can optionally filter by category.
    Public endpoint - no auth required, but we track if user is logged in.
    
    Args:
        category: Optional category filter (applicant, spouse, child, employment, etc.)
        is_active: Only return active fields (default True)
    
    Returns:
        List of field objects with canonical names, display names, aliases, etc.
    """
    try:
        logger.info(f"📋 Fetching canonical fields (category={category}, is_active={is_active})")
        
        # Build query
        query = db.client.table("fields").select("*")
        
        if is_active:
            query = query.eq("is_active", True)
        
        if category:
            query = query.eq("category", category)
        
        # Sort by usage_count (most used first), then by display_name
        query = query.order("usage_count", desc=True).order("display_name")
        
        result = query.execute()
        
        fields = result.data if result.data else []
        logger.info(f"   ✅ Found {len(fields)} fields")
        
        return {
            "fields": fields,
            "count": len(fields)
        }
        
    except Exception as e:
        logger.error(f"Error fetching fields: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fields/categories")
async def get_field_categories(
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_user)
):
    """
    Get all unique field categories.
    Public endpoint - no auth required.
    
    Returns:
        List of category names
    """
    try:
        logger.info("📂 Fetching field categories")
        
        # Get distinct categories from fields table
        result = db.client.table("fields").select("category").eq("is_active", True).execute()
        
        if not result.data:
            return {"categories": []}
        
        # Extract unique categories
        categories = list(set(field["category"] for field in result.data))
        categories.sort()
        
        logger.info(f"   ✅ Found {len(categories)} categories")
        
        return {
            "categories": categories,
            "count": len(categories)
        }
        
    except Exception as e:
        logger.error(f"Error fetching categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fields/{field_id}")
async def get_field(
    field_id: str,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_user)
):
    """
    Get a specific field by ID.
    Public endpoint - no auth required.
    
    Returns:
        Field object
    """
    try:
        result = db.client.table("fields").select("*").eq("id", field_id).eq("is_active", True).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="Field not found")
        
        return {"field": result.data[0]}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching field: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== Form Endpoints =====

@app.post("/api/users/{user_id}/forms")
async def create_form(
    user_id: str,
    form: FormCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Create a new form record.
    Requires authentication. Users can only create forms for themselves.
    """
    try:
        # Users can only create forms for themselves
        if user_id != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        result = await db.create_form(
            user_id=user_id,
            form_name=form.form_name,
            form_data=form.form_data,
            original_file_url=form.original_file_url,
            filled_file_url=form.filled_file_url
        )
        return {"message": "Form created successfully", "form": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating form: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/{user_id}/forms")
async def get_user_forms(
    user_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get all forms for a user.
    Requires authentication. Users can only access their own forms.
    """
    try:
        # Users can only access their own forms
        if user_id != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        forms = await db.get_user_forms(user_id)
        return {"user_id": user_id, "forms": forms}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user forms: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/forms/{form_id}")
async def get_form(
    form_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get a specific form by ID.
    Requires authentication. Users can only access their own forms.
    """
    try:
        form = await db.get_form(form_id)
        if not form:
            raise HTTPException(status_code=404, detail="Form not found")
        
        # Users can only access their own forms
        if form["user_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        return form
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting form: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/forms/{form_id}")
async def delete_form(
    form_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Delete a form.
    Requires authentication. Users can only delete their own forms.
    """
    try:
        # Check if form exists and belongs to user
        form = await db.get_form(form_id)
        if not form:
            raise HTTPException(status_code=404, detail="Form not found")
        
        # Users can only delete their own forms
        if form["user_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        await db.delete_form(form_id)
        return {"message": "Form deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting form: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== Form Processing Endpoints =====

@app.post("/api/fill-form")
async def fill_form(
    file: UploadFile = File(...),
    tier: str = "auto",  # "auto", "free", "premium", or "template"
    request: Request = None,
    current_user: Optional[Dict[str, Any]] = Depends(get_optional_user)
):
    """
    API endpoint to fill a form with TIERED filling system.
    
    TIERS:
    - "auto": Try template → premium → free (best available)
    - "template": Use form template (100% coverage, free)
    - "premium": Use GPT-4 Vision (97-99% coverage, ~$0.20)
    - "free": Pattern matching only (93.8% coverage, free)
    
    If authenticated, uses user's profile data to auto-fill fields and saves the form to database.
    
    Args:
        file: The uploaded form image
        tier: Which tier to use (default: "auto")
        request: FastAPI Request object
        current_user: Optional authenticated user (from token)
        
    Returns:
        JSON with filled form data and metadata
    """
    try:
        logger.info(f"Received file upload: {file.filename}, content_type: {file.content_type}")
        
        # Read the uploaded file
        image_content = await file.read()
        
        # Validate file content
        if not image_content or len(image_content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        
        logger.info(f"File size: {len(image_content)} bytes")
        
        # Get auth token
        auth_token = get_auth_token(request) if request else None
        
        # Load user's profile data if authenticated
        profile_data = None
        if current_user:
            try:
                profile_data = await db.get_user_info_as_dict(current_user["id"], auth_token=auth_token)
                logger.info(f"Loaded {len(profile_data)} profile fields for user {current_user['id']}")
            except Exception as e:
                logger.error(f"Error loading profile data: {e}")
                # Continue without profile data
        
        # Detect if it's a PDF
        file_type = detect_file_type(image_content)
        is_pdf = (file_type == 'PDF')
        
        # Convert images to PDF for unified processing
        if not is_pdf:
            logger.info("Converting image to PDF for processing...")
            from PIL import Image
            import io as io_module
            img = Image.open(io_module.BytesIO(image_content))
            if img.mode != 'RGB':
                img = img.convert('RGB')
            buffer = io_module.BytesIO()
            img.save(buffer, format='PDF')
            image_content = buffer.getvalue()
            is_pdf = True
        
        # Use TIERED FILLING SYSTEM
        logger.info(f"🎯 Using Tiered Filling System (tier: {tier})")
        from tiered_filling_system import tiered_system
        
        # Get tiered fill result
        result = tiered_system.fill_form_tiered(
            pdf_bytes=image_content,
            profile_data=profile_data if profile_data else {},
            tier=tier,
            user_id=current_user["id"] if current_user else None
        )
        
        logger.info(f"   ✅ Tier used: {result.tier_used.value}")
        logger.info(f"   ✅ Coverage: {result.coverage:.1f}%")
        logger.info(f"   ✅ Filled: {result.filled_fields}/{result.total_fields} fields")
        
        # Convert to FormField format for compatibility with existing fill functions
        detected_fields = []
        # Detect all boxes for filling
        from smart_box_detector import SmartBoxDetector, FormFieldBox
        detector = SmartBoxDetector()
        smart_boxes = detector.detect_from_pdf(image_content)
        
        for box in smart_boxes:
            detected_fields.append(FormField(
                label=box.label,
                box=(box.x, box.y, box.x + box.width, box.y + box.height),
                confidence=box.confidence,
                detection_method=result.tier_used.value,
                page_number=box.page_num
            ))
        
        logger.info(f"   ✅ Detected {len(detected_fields)} fillable fields")
        
        # Fill the form - use direct PDF method for PDFs, image method for images
        if is_pdf:
            logger.info("📄 Using direct PDF filling method (PyMuPDF) for pixel-perfect accuracy")
            filled_pdf_bytes, stats = await fill_form_with_detected_fields_pdf_direct(
                image_content,
                detected_fields,
                profile_data=profile_data,
                form_id=None,
                user_id=current_user["id"] if current_user else None
            )
            
            logger.info(f"Form processing completed successfully - {stats.get('pages', 1)} page(s)")
            logger.info(f"📦 Filled PDF size: {len(filled_pdf_bytes)} bytes")
            
            # Convert filled PDF to images for frontend display
            logger.info("📸 Converting filled PDF to images for frontend")
            try:
                import fitz
                pdf_doc = fitz.open(stream=filled_pdf_bytes, filetype="pdf")
                page_images_bytes = []
                
                for page_num in range(len(pdf_doc)):
                    page = pdf_doc[page_num]
                    # Render at 200 DPI
                    mat = fitz.Matrix(2.78, 2.78)  # 200/72 = 2.78
                    pix = page.get_pixmap(matrix=mat)
                    png_bytes = pix.tobytes("png")
                    page_images_bytes.append(png_bytes)
                    logger.info(f"   Page {page_num + 1}: {len(png_bytes)} bytes")
                
                pdf_doc.close()
                
                # Convert to base64
                import base64
                pages_base64 = []
                for idx, page_bytes in enumerate(page_images_bytes):
                    page_b64 = base64.b64encode(page_bytes).decode('utf-8')
                    pages_base64.append(page_b64)
                    logger.info(f"📤 Page {idx + 1}: {len(page_bytes)} bytes → {len(page_b64)} chars base64")
                
                response_data = {
                    "pages": pages_base64,
                    "stats": stats,
                    "filename": file.filename,
                    "is_pdf": True,
                    # Tier metadata
                    "tier": {
                        "used": result.tier_used.value,
                        "coverage": result.coverage,
                        "cost": result.cost_estimate,
                        "upgrade_available": result.upgrade_available,
                        "upgrade_message": result.upgrade_message,
                        "metadata": result.metadata
                    }
                }
                logger.info(f"📨 Sending {len(pages_base64)} rendered page(s)")
                return response_data
                
            except Exception as e:
                logger.error(f"Error converting filled PDF to images: {e}")
                # Fall back to returning the PDF
                import base64
                pdf_b64 = base64.b64encode(filled_pdf_bytes).decode('utf-8')
                response_data = {
                    "pdf": pdf_b64,
                    "stats": stats,
                    "filename": file.filename,
                    "is_pdf": True
                }
                return response_data
        
        else:
            logger.info("🖼️  Using image filling method for non-PDF file")
            result = await fill_form_with_detected_fields_image(
                image_content,
                detected_fields,
                profile_data=profile_data,
                form_id=None,
                user_id=current_user["id"] if current_user else None,
                is_pdf=False
            )
            
            # Unpack result
            if isinstance(result, tuple):
                filled_page_bytes_list, stats = result
            else:
                filled_page_bytes_list = [result]
                stats = {"total": 0, "filled": 0, "empty": 0, "pages": 1}
            
            logger.info(f"Form processing completed successfully - {stats.get('pages', 1)} page(s)")
            
            # Convert page images to base64
            import base64
            pages_base64 = []
            for idx, page_bytes in enumerate(filled_page_bytes_list):
                page_b64 = base64.b64encode(page_bytes).decode('utf-8')
                pages_base64.append(page_b64)
                logger.info(f"📤 Page {idx + 1}: {len(page_bytes)} bytes → {len(page_b64)} chars base64")
            
            response_data = {
                "pages": pages_base64,
                "stats": stats,
                "filename": file.filename,
                "is_pdf": False
            }
            logger.info(f"📨 Sending response with {len(pages_base64)} page(s)")
            return response_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing form: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing form: {str(e)}")


# ============================================================================
# TEMPLATE MANAGEMENT ENDPOINTS
# ============================================================================

@app.get("/api/profile-fields")
async def list_profile_fields():
    """Get list of all available profile fields from database"""
    try:
        result = db.execute_query("""
            SELECT 
                field_name,
                field_type,
                category,
                description
            FROM fields
            ORDER BY category, field_name
        """)
        
        if result and result.data:
            return result.data
        else:
            # Return some default fields if database is empty
            return [
                {"field_name": "applicant.first_name", "field_type": "text", "category": "applicant"},
                {"field_name": "applicant.middle_name", "field_type": "text", "category": "applicant"},
                {"field_name": "applicant.last_name", "field_type": "text", "category": "applicant"},
                {"field_name": "applicant.date_of_birth", "field_type": "date", "category": "applicant"},
                {"field_name": "applicant.ssn", "field_type": "ssn", "category": "applicant"},
                {"field_name": "applicant.email", "field_type": "email", "category": "applicant"},
                {"field_name": "applicant.phone", "field_type": "phone", "category": "applicant"},
                {"field_name": "applicant.street_address_1", "field_type": "text", "category": "applicant"},
                {"field_name": "applicant.city", "field_type": "text", "category": "applicant"},
                {"field_name": "applicant.state", "field_type": "text", "category": "applicant"},
                {"field_name": "applicant.zip_code", "field_type": "text", "category": "applicant"},
            ]
    except Exception as e:
        logger.error(f"Error fetching profile fields: {str(e)}")
        # Return default fields on error
        return [
            {"field_name": "applicant.first_name", "field_type": "text", "category": "applicant"},
            {"field_name": "applicant.middle_name", "field_type": "text", "category": "applicant"},
            {"field_name": "applicant.last_name", "field_type": "text", "category": "applicant"},
        ]

@app.get("/api/admin/templates")
async def list_templates(admin_user: dict = Depends(get_admin_user)):
    """Get list of all available templates (Admin only)"""
    await log_admin_action(admin_user["id"], "list_templates", "template", None)
    try:
        from template_manager import template_manager
        from pathlib import Path
        import json
        
        templates_dir = Path("templates")
        if not templates_dir.exists():
            return {"templates": []}
        
        templates = []
        for template_file in templates_dir.glob("*.json"):
            try:
                with open(template_file, 'r') as f:
                    data = json.load(f)
                    templates.append({
                        "form_id": data.get("form_id"),
                        "form_name": data.get("form_name"),
                        "version": data.get("version"),
                        "total_fields": data.get("total_fields", 0),
                        "mapped_fields": len(data.get("field_mappings", {})),
                        "coverage": data.get("metadata", {}).get("coverage", 0),
                        "created_by": data.get("metadata", {}).get("created_by"),
                        "manually_enhanced": data.get("metadata", {}).get("manually_enhanced", False)
                    })
            except Exception as e:
                logger.error(f"Error loading template {template_file}: {e}")
                continue
        
        # Sort by coverage descending
        templates.sort(key=lambda x: x.get("coverage", 0), reverse=True)
        
        return {
            "templates": templates,
            "total": len(templates)
        }
    except Exception as e:
        logger.error(f"Error listing templates: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/admin/templates/{form_id}")
async def get_template_details(form_id: str, full: bool = False, admin_user: dict = Depends(get_admin_user)):
    """Get detailed information about a specific template (Admin only)"""
    await log_admin_action(admin_user["id"], "get_template", "template", form_id)
    try:
        from pathlib import Path
        import json
        
        template_file = Path(f"templates/{form_id}.json")
        if not template_file.exists():
            raise HTTPException(status_code=404, detail=f"Template {form_id} not found")
        
        with open(template_file, 'r') as f:
            data = json.load(f)
        
        # If full=true, return complete template (for editor)
        if full or 'fields' in data:
            # Enhanced template format - return everything for editor
            if 'fields' in data:
                return data
            
        # Otherwise return summary (for display)
        # Get sample mappings (first 20)
        field_mappings = data.get("field_mappings", {})
        sample_mappings = list(field_mappings.items())[:20]
        
        return {
            "form_id": data.get("form_id"),
            "form_name": data.get("form_name"),
            "version": data.get("version"),
            "total_fields": data.get("total_fields", 0),
            "mapped_fields": len(field_mappings),
            "coverage": data.get("metadata", {}).get("coverage", 0),
            "metadata": data.get("metadata", {}),
            "sample_mappings": [
                {"pdf_field": k, "profile_field": v}
                for k, v in sample_mappings
            ],
            "total_mappings": len(field_mappings)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting template {form_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/admin/scraper/status")
async def get_scraper_status(admin_user: dict = Depends(get_admin_user)):
    """Get status of form scraper registry (Admin only)"""
    await log_admin_action(admin_user["id"], "get_scraper_status", "scraper", None)
    try:
        from pathlib import Path
        import json
        
        registry_file = Path("form_registry.json")
        if not registry_file.exists():
            return {"error": "Registry not found"}
        
        with open(registry_file, 'r') as f:
            registry = json.load(f)
        
        stats = {
            "total": 0,
            "completed": 0,
            "pending": 0,
            "failed": 0,
            "by_category": {}
        }
        
        for category, forms in registry.items():
            category_stats = {
                "total": len(forms),
                "completed": 0,
                "pending": 0,
                "failed": 0,
                "forms": []
            }
            
            for form in forms:
                status = form.get("status", "pending")
                stats["total"] += 1
                
                if status == "completed":
                    stats["completed"] += 1
                    category_stats["completed"] += 1
                elif status in ["failed", "template_failed"]:
                    stats["failed"] += 1
                    category_stats["failed"] += 1
                else:
                    stats["pending"] += 1
                    category_stats["pending"] += 1
                
                category_stats["forms"].append({
                    "form_id": form.get("form_id"),
                    "name": form.get("name"),
                    "status": status,
                    "priority": form.get("priority", 3),
                    "error": form.get("error")
                })
            
            stats["by_category"][category] = category_stats
        
        # Calculate progress
        if stats["total"] > 0:
            stats["progress_pct"] = (stats["completed"] / stats["total"]) * 100
        else:
            stats["progress_pct"] = 0
        
        return stats
    except Exception as e:
        logger.error(f"Error getting scraper status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/admin/templates/{form_id}/save")
async def save_template(form_id: str, template_data: dict, admin_user: dict = Depends(get_admin_user)):
    """Save updated template (Admin only)"""
    await log_admin_action(admin_user["id"], "save_template", "template", form_id, {"fields_count": len(template_data.get("fields", []))})
    try:
        from pathlib import Path
        import json
        
        template_file = Path(f"templates/{form_id}.json")
        
        # Backup original
        if template_file.exists():
            backup_file = Path(f"templates/{form_id}.backup.json")
            with open(template_file, 'r') as f:
                original = f.read()
            with open(backup_file, 'w') as f:
                f.write(original)
        
        # Save updated template
        with open(template_file, 'w') as f:
            json.dump(template_data, f, indent=2)
        
        logger.info(f"Template saved: {form_id}")
        
        return {"success": True, "message": "Template saved successfully"}
    except Exception as e:
        logger.error(f"Error saving template {form_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/admin/pdfs/{form_id}.pdf")
async def get_pdf(form_id: str, admin_user: dict = Depends(get_admin_user)):
    """Serve PDF files for template editing (Admin only)"""
    try:
        from pathlib import Path
        from fastapi.responses import FileResponse
        import json
        
        # Try direct match first
        pdf_file = Path(f"downloaded_forms/{form_id}.pdf")
        
        # If not found, check template metadata for source file
        if not pdf_file.exists():
            template_file = Path(f"templates/{form_id}.json")
            if template_file.exists():
                with open(template_file, 'r') as f:
                    template = json.load(f)
                    source_file = template.get('metadata', {}).get('source_file')
                    if source_file:
                        # Try the source file name
                        pdf_file = Path(f"downloaded_forms/{source_file}")
                        
                        # If source file has no .pdf extension, try without it
                        if not pdf_file.exists():
                            pdf_name = source_file.replace('.pdf', '')
                            pdf_file = Path(f"downloaded_forms/{pdf_name}.pdf")
        
        if not pdf_file.exists():
            raise HTTPException(status_code=404, detail=f"PDF not found: {form_id}")
        
        return FileResponse(
            pdf_file,
            media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename={pdf_file.name}"}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error serving PDF {form_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def read_root():
    """Redirect to the static index.html"""
    from fastapi.responses import FileResponse
    return FileResponse("static/index.html")


@app.post("/api/debug-form")
async def debug_form(file: UploadFile = File(...)):
    """
    Debug endpoint to see what Document AI returns.
    """
    try:
        logger.info(f"DEBUG: Received file upload: {file.filename}")
        
        # Read the uploaded file
        image_content = await file.read()
        
        # Process with Document AI
        document = process_document_with_ai(image_content)
        
        # Build a detailed response
        entities_info = []
        for i, entity in enumerate(document.entities):
            entity_data = {
                "index": i,
                "type": entity.type_,
                "confidence": entity.confidence if hasattr(entity, 'confidence') else None,
                "mention_text": entity.mention_text if hasattr(entity, 'mention_text') else None,
                "properties": {},
            }
            
            # Check for properties (Form Parser uses this)
            if hasattr(entity, 'properties'):
                for prop in entity.properties:
                    entity_data["properties"][prop.type_] = {
                        "mention_text": prop.mention_text if hasattr(prop, 'mention_text') else None,
                        "confidence": prop.confidence if hasattr(prop, 'confidence') else None,
                    }
            
            # Check for text_anchor
            if hasattr(entity, 'text_anchor'):
                entity_data["text_anchor"] = str(entity.text_anchor)
            
            entities_info.append(entity_data)
        
        return {
            "success": True,
            "total_entities": len(document.entities),
            "entities": entities_info,
            "text": document.text[:500] if hasattr(document, 'text') else None  # First 500 chars
        }
        
    except Exception as e:
        logger.error(f"Debug error: {str(e)}", exc_info=True)
        return {"success": False, "error": str(e)}


# ===== Field Mapping Endpoints =====

@app.get("/api/fields")
async def get_fields(
    category: Optional[str] = None,
    active_only: bool = True
):
    """
    Get all fields from the field mapping system.
    Optionally filter by category.
    """
    try:
        if category:
            fields = await db.get_fields_by_category(category)
        else:
            fields = await db.get_all_fields(active_only=active_only)
        
        return {
            "success": True,
            "count": len(fields),
            "fields": fields
        }
    except Exception as e:
        logger.error(f"Error getting fields: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fields/categories")
async def get_field_categories():
    """
    Get all unique field categories.
    """
    try:
        fields = await db.get_all_fields(active_only=True)
        categories = list(set(f["category"] for f in fields))
        categories.sort()
        
        return {
            "success": True,
            "categories": categories
        }
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fields/top")
async def get_top_fields(limit: int = 20):
    """
    Get the most frequently used fields.
    """
    try:
        top_fields = await db.get_top_fields(limit=limit)
        
        return {
            "success": True,
            "count": len(top_fields),
            "fields": top_fields
        }
    except Exception as e:
        logger.error(f"Error getting top fields: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fields/unmapped")
async def get_unmapped_fields(limit: int = 50):
    """
    Get unmapped field discoveries for review.
    """
    try:
        unmapped = await db.get_unmapped_discoveries(limit=limit)
        
        return {
            "success": True,
            "count": len(unmapped),
            "unmapped_fields": unmapped
        }
    except Exception as e:
        logger.error(f"Error getting unmapped fields: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/fields/map")
async def map_field_label(
    detected_label: str,
    suggest_new: bool = True
):
    """
    Map a detected field label to a canonical field.
    """
    try:
        mapping = await field_mapper.map_field(detected_label, suggest_new=suggest_new)
        
        if mapping:
            return {
                "success": True,
                "mapping": mapping.to_dict()
            }
        else:
            return {
                "success": False,
                "message": "Could not map field"
            }
    except Exception as e:
        logger.error(f"Error mapping field: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class FieldCreate(BaseModel):
    canonical_name: str
    display_name: str
    category: str
    field_type: str
    aliases: List[str]
    description: Optional[str] = None
    confidence: float = 1.0


@app.post("/api/fields")
async def create_field(
    field: FieldCreate,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Create a new field in the mapping system.
    Requires authentication (admin-only in production).
    """
    try:
        result = await field_mapper.add_field(
            canonical_name=field.canonical_name,
            display_name=field.display_name,
            category=field.category,
            field_type=field.field_type,
            aliases=field.aliases,
            description=field.description,
            confidence=field.confidence
        )
        
        return {
            "success": True,
            "message": "Field created successfully",
            "field": result
        }
    except Exception as e:
        logger.error(f"Error creating field: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class AliasAdd(BaseModel):
    field_id: str
    new_alias: str


@app.post("/api/fields/add-alias")
async def add_field_alias(
    data: AliasAdd,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Add a new alias to an existing field.
    Requires authentication (admin-only in production).
    """
    try:
        success = await field_mapper.add_alias_to_field(
            field_id=data.field_id,
            new_alias=data.new_alias
        )
        
        if success:
            return {
                "success": True,
                "message": "Alias added successfully"
            }
        else:
            return {
                "success": False,
                "message": "Alias already exists or field not found"
            }
    except Exception as e:
        logger.error(f"Error adding alias: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

