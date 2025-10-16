#!/bin/bash
# 🚀 Build Your Template Library
# Run this to scrape all high-value forms and build templates

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🕷️  FORM SCRAPER - Building Template Library"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "This will download ~24 popular government forms and build templates."
echo "Expected time: 20-30 minutes"
echo ""
echo "Categories:"
echo "  • Immigration (10 forms)"
echo "  • Federal Tax (8 forms)"
echo "  • Employment (3 forms)"
echo "  • Benefits (2 forms)"
echo "  • Legal (1 form)"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]
then
    echo "Cancelled."
    exit 1
fi

echo ""
echo "🚀 Starting scrape..."
echo ""

# Run the scraper
python3 form_scraper.py scrape-all

# Show final status
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 Final Status:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
python3 form_scraper.py status

echo ""
echo "✅ Done! Check templates/ directory for all your new templates."
echo ""
echo "Next steps:"
echo "  1. Review any failed downloads: python3 form_scraper.py retry-failed"
echo "  2. Test templates through your frontend"
echo "  3. Enhance low-coverage templates: python3 create_template.py enhance <form_id>"
echo ""

