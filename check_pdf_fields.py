#!/usr/bin/env python3
"""Check if I-130 PDF has actual form fields (AcroForms)"""
import fitz
import sys

pdf_path = "i-130.pdf"

try:
    doc = fitz.open(pdf_path)
    print(f"📄 PDF: {pdf_path}")
    print(f"   Pages: {len(doc)}")
    
    total_widgets = 0
    for page_num in range(len(doc)):
        page = doc[page_num]
        widgets = page.widgets()
        
        if widgets:
            print(f"\n📋 Page {page_num + 1}: {len(widgets)} form fields")
            for i, widget in enumerate(widgets[:5]):  # Show first 5
                print(f"   {i+1}. {widget.field_name} ({widget.field_type_string})")
                print(f"      Rect: {widget.rect}")
            if len(widgets) > 5:
                print(f"   ... and {len(widgets) - 5} more")
            total_widgets += len(widgets)
    
    if total_widgets == 0:
        print("\n❌ NO ACROFORM FIELDS FOUND")
        print("   This PDF is just a scanned image or flattened PDF")
        print("   We need to detect the EMPTY BOXES visually")
    else:
        print(f"\n✅ Found {total_widgets} total form fields!")
        print("   We can use these native PDF fields for perfect placement")
    
    doc.close()
    
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)

