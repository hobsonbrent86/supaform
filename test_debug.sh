#!/bin/bash

# Test script to call the debug endpoint
# Usage: ./test_debug.sh path/to/your/form.png

if [ -z "$1" ]; then
    echo "Usage: $0 <path-to-form-file>"
    exit 1
fi

echo "Calling debug endpoint with file: $1"
echo ""

curl -X POST "http://localhost:8000/api/debug-form" \
  -F "file=@$1" \
  -H "Accept: application/json" | python3 -m json.tool

echo ""
echo "Done!"


