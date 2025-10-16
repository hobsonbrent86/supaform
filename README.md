# AI Form Filler

An AI-powered form filler application that uses Google Cloud Document AI to automatically fill out forms with pre-defined data.

## Features

- 🤖 AI-powered form parsing using Google Cloud Document AI
- 📄 Upload form images and get them filled automatically
- 🎨 Modern, responsive UI with no framework dependencies
- ⚡ Fast processing with FastAPI backend

## Tech Stack

- **Backend**: Python with FastAPI
- **AI Service**: Google Cloud Document AI (Form Parser Processor)
- **Image Processing**: Pillow
- **Frontend**: Vanilla HTML, CSS, and JavaScript

## Project Structure

```
/
├── main.py              # FastAPI backend application
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── static/
    ├── index.html      # Frontend UI
    └── script.js       # Frontend logic
```

## Prerequisites

1. Python 3.8 or higher
2. Google Cloud Platform account with Document AI API enabled
3. A Document AI Form Parser processor created

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Google Cloud Document AI

You need to set up Google Cloud Document AI and obtain the following credentials:

1. Create a GCP project
2. Enable the Document AI API
3. Create a Form Parser processor
4. Download service account credentials

Set the following environment variables:

```bash
export GCP_PROJECT_ID="your-project-id"
export GCP_LOCATION="us"  # or your processor location
export GCP_PROCESSOR_ID="your-processor-id"
export GOOGLE_APPLICATION_CREDENTIALS="path/to/your/service-account-key.json"
```

### 3. Run the Application

```bash
python main.py
```

Or using uvicorn directly:

```bash
uvicorn main:app --reload
```

The application will start at `http://localhost:8000`

## Usage

1. Open your browser and navigate to `http://localhost:8000`
2. Click "Choose Form Image" and select a form image file
3. Click "Fill Form" to process the form
4. The AI will parse the form and fill it with the pre-defined data
5. View the completed form on the page

## Configuration

### Dummy Data

The application currently uses hardcoded dummy data in `main.py`:

```python
DUMMY_DATA = {
    "first name": "John",
    "last name": "Doe",
    "address": "123 Main St, Anytown, USA",
    "date": "2025-10-13"
}
```

You can modify this dictionary to include different fields and values based on your form requirements.

### Font Configuration

The application attempts to load TrueType fonts from common system locations:
- macOS: `/System/Library/Fonts/Supplemental/Arial.ttf`
- Linux: `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`
- Windows: `C:\Windows\Fonts\arial.ttf`

If no font is found, it falls back to the default PIL font.

## API Documentation

### POST /api/fill-form

Upload a form image to be filled with AI-parsed data.

**Request:**
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: Form data with a file field

**Response:**
- Content-Type: `image/png`
- Body: The filled form as a PNG image

**Example using curl:**

```bash
curl -X POST "http://localhost:8000/api/fill-form" \
  -F "file=@/path/to/your/form.png" \
  --output filled_form.png
```

## Troubleshooting

### Authentication Error

If you get authentication errors, ensure:
1. The `GOOGLE_APPLICATION_CREDENTIALS` environment variable is set correctly
2. Your service account has the necessary permissions
3. The Document AI API is enabled in your GCP project

### No Text Appearing on Form

If the AI parses the form but no text appears:
1. Check that the entity types in the Document AI response match your `DUMMY_DATA` keys (case-insensitive)
2. Verify the bounding box coordinates are being calculated correctly
3. Try adjusting the font size in the code

### Font Issues

If text appears but looks wrong:
1. Verify the font path is correct for your system
2. Try using a different font or adjust the font size
3. The application will use a default font if no TrueType font is found

## Development

To run in development mode with auto-reload:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## License

MIT License


