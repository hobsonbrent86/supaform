#!/bin/bash
# Quick test script to verify the fix works

echo "============================================"
echo "🎯 SUPAFORM FIX VERIFICATION"
echo "============================================"
echo ""

# Check Python
echo "1. Checking Python..."
python3 --version || { echo "❌ Python 3 not found"; exit 1; }
echo "   ✅ Python OK"
echo ""

# Check dependencies
echo "2. Checking dependencies..."
python3 -c "import cv2" 2>/dev/null || { echo "   ⚠️  opencv-python not installed: pip install opencv-python"; }
python3 -c "import numpy" 2>/dev/null || { echo "   ⚠️  numpy not installed: pip install numpy"; }
python3 -c "import PIL" 2>/dev/null || { echo "   ⚠️  Pillow not installed: pip install Pillow"; }
python3 -c "import fitz" 2>/dev/null && echo "   ✅ PyMuPDF installed" || { 
    echo "   ❌ PyMuPDF (fitz) not installed"
    echo "      Install with: pip install PyMuPDF"
    exit 1
}
echo ""

# Check form file
echo "3. Checking test form..."
if [ -f "static/i-130 (1).png" ]; then
    echo "   ✅ i-130 form found"
else
    echo "   ⚠️  i-130 form not found at: static/i-130 (1).png"
    echo "      Please make sure the test form is in the right place"
fi
echo ""

# Run detection test
echo "4. Running smart box detection test..."
echo "   (This will show how many actual boxes are detected)"
echo ""
python3 test_smart_detection.py
TEST_RESULT=$?
echo ""

if [ $TEST_RESULT -eq 0 ]; then
    echo "============================================"
    echo "✅ TEST PASSED"
    echo "============================================"
    echo ""
    echo "Next steps:"
    echo "1. Start the server: uvicorn main:app --reload"
    echo "2. Open http://localhost:8000"
    echo "3. Upload the i-130 form"
    echo "4. Check if text appears INSIDE the boxes"
    echo ""
else
    echo "============================================"
    echo "❌ TEST FAILED"
    echo "============================================"
    echo ""
    echo "Check the output above for errors."
    echo "Common issues:"
    echo "- Missing dependencies (install with pip)"
    echo "- Form file not found (check path)"
    echo "- PDF has no detectable boxes (try a different form)"
    echo ""
fi

