#!/usr/bin/env python3
"""
🚀 Form Scraper & Template Builder
Downloads popular forms and auto-generates templates

Usage:
    python form_scraper.py scrape-all          # Download & build everything
    python form_scraper.py scrape immigration  # Just immigration forms
    python form_scraper.py status              # Show progress
    python form_scraper.py retry-failed        # Retry failed downloads
"""

import json
import os
import sys
import time
import requests
from pathlib import Path
from datetime import datetime
import subprocess

# Paths
REGISTRY_FILE = Path("form_registry.json")
DOWNLOADS_DIR = Path("downloaded_forms")
TEMPLATES_DIR = Path("templates")
LOG_FILE = Path("scraper.log")

# Create dirs
DOWNLOADS_DIR.mkdir(exist_ok=True)
TEMPLATES_DIR.mkdir(exist_ok=True)


class FormScraper:
    """Scrapes forms and builds templates like a boss"""
    
    def __init__(self):
        self.registry = self.load_registry()
        self.stats = {
            'downloaded': 0,
            'failed': 0,
            'templates_created': 0,
            'skipped': 0
        }
    
    def load_registry(self):
        """Load form registry"""
        with open(REGISTRY_FILE, 'r') as f:
            return json.load(f)
    
    def save_registry(self):
        """Save updated registry"""
        with open(REGISTRY_FILE, 'w') as f:
            json.dump(self.registry, f, indent=2)
    
    def log(self, message):
        """Log to file and console"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] {message}"
        print(log_msg)
        with open(LOG_FILE, 'a') as f:
            f.write(log_msg + "\n")
    
    def download_form(self, form_data):
        """Download a single form"""
        form_id = form_data['form_id']
        url = form_data['url']
        
        # Skip if already completed
        if form_data.get('status') == 'completed':
            self.log(f"⏭️  SKIP: {form_id} (already completed)")
            self.stats['skipped'] += 1
            return None
        
        # Download path
        filename = f"{form_id}.pdf"
        filepath = DOWNLOADS_DIR / filename
        
        try:
            self.log(f"📥 Downloading: {form_id} from {url}")
            
            # Download with timeout
            response = requests.get(url, timeout=30, headers={
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            })
            response.raise_for_status()
            
            # Verify it's a PDF
            if not response.content.startswith(b'%PDF'):
                raise ValueError("Downloaded file is not a valid PDF")
            
            # Save
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            size_kb = len(response.content) / 1024
            self.log(f"✅ Downloaded: {form_id} ({size_kb:.1f} KB)")
            self.stats['downloaded'] += 1
            
            return filepath
            
        except Exception as e:
            self.log(f"❌ FAILED: {form_id} - {str(e)}")
            form_data['status'] = 'failed'
            form_data['error'] = str(e)
            form_data['failed_at'] = datetime.now().isoformat()
            self.stats['failed'] += 1
            return None
    
    def create_template(self, form_data, pdf_path):
        """Create template using create_template_auto.py (Document AI + manual refinement)"""
        form_id = form_data['form_id']
        form_name = form_data['name']
        version = form_data.get('version', 'current')
        
        try:
            self.log(f"🤖 Auto-creating template with Document AI: {form_id}")
            
            # Run create_template_auto.py (uses Document AI for field detection)
            cmd = [
                'python3',
                'create_template_auto.py',
                str(pdf_path),
                form_id
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120  # 2 min max per template
            )
            
            if result.returncode == 0:
                # Check template was created
                template_path = TEMPLATES_DIR / f"{form_id}.json"
                if template_path.exists():
                    # Read template to get stats
                    with open(template_path, 'r') as f:
                        template = json.load(f)
                    
                    coverage = template.get('metadata', {}).get('coverage', 0)
                    total_fields = template.get('metadata', {}).get('total_fields', 0)
                    
                    self.log(f"✅ Template auto-created: {form_id} ({total_fields} fields, {coverage}% coverage)")
                    form_data['status'] = 'needs_review'  # Needs manual refinement
                    form_data['completed_at'] = datetime.now().isoformat()
                    form_data['template_path'] = str(template_path)
                    form_data['auto_coverage'] = coverage
                    form_data['total_fields'] = total_fields
                    self.stats['templates_created'] += 1
                    return True
                else:
                    raise FileNotFoundError(f"Template file not created: {template_path}")
            else:
                raise RuntimeError(f"create_template_auto.py failed: {result.stderr}")
                
        except Exception as e:
            self.log(f"❌ Template creation failed: {form_id} - {str(e)}")
            form_data['status'] = 'template_failed'
            form_data['error'] = str(e)
            self.stats['failed'] += 1
            return False
    
    def scrape_category(self, category):
        """Scrape all forms in a category"""
        if category not in self.registry:
            self.log(f"❌ Unknown category: {category}")
            return
        
        forms = self.registry[category]
        self.log(f"\n{'='*60}")
        self.log(f"📂 CATEGORY: {category.upper()}")
        self.log(f"   Forms: {len(forms)}")
        self.log(f"{'='*60}\n")
        
        for form_data in forms:
            # Download
            pdf_path = self.download_form(form_data)
            
            if pdf_path:
                # Create template
                self.create_template(form_data, pdf_path)
                
                # Save progress after each form
                self.save_registry()
            
            # Be nice to servers
            time.sleep(2)
    
    def scrape_all(self):
        """Scrape ALL categories"""
        start_time = time.time()
        self.log("\n" + "="*60)
        self.log("🚀 STARTING FULL SCRAPE")
        self.log("="*60 + "\n")
        
        for category in self.registry.keys():
            self.scrape_category(category)
        
        # Final stats
        elapsed = time.time() - start_time
        self.log("\n" + "="*60)
        self.log("📊 FINAL STATS")
        self.log("="*60)
        self.log(f"✅ Downloaded: {self.stats['downloaded']}")
        self.log(f"🔨 Templates Created: {self.stats['templates_created']}")
        self.log(f"⏭️  Skipped: {self.stats['skipped']}")
        self.log(f"❌ Failed: {self.stats['failed']}")
        self.log(f"⏱️  Time: {elapsed/60:.1f} minutes")
        self.log("="*60 + "\n")
    
    def show_status(self):
        """Show current status of all forms"""
        print("\n" + "="*80)
        print("📊 FORM SCRAPER STATUS")
        print("="*80 + "\n")
        
        total = 0
        completed = 0
        pending = 0
        failed = 0
        
        for category, forms in self.registry.items():
            print(f"\n📂 {category.upper()}")
            print("-" * 80)
            
            for form in forms:
                status = form.get('status', 'pending')
                form_id = form['form_id'].ljust(15)
                form_name = form['name'][:40].ljust(40)
                
                if status == 'completed':
                    icon = "✅"
                    completed += 1
                elif status == 'pending':
                    icon = "⏳"
                    pending += 1
                else:
                    icon = "❌"
                    failed += 1
                
                print(f"  {icon} {form_id} {form_name} [{status}]")
                total += 1
        
        # Summary
        print("\n" + "="*80)
        print(f"Total: {total} | Completed: {completed} | Pending: {pending} | Failed: {failed}")
        
        if completed > 0:
            pct = (completed / total) * 100
            print(f"Progress: {pct:.1f}%")
        
        print("="*80 + "\n")
    
    def retry_failed(self):
        """Retry all failed downloads"""
        self.log("\n🔄 RETRYING FAILED DOWNLOADS\n")
        
        for category, forms in self.registry.items():
            for form_data in forms:
                if form_data.get('status') in ['failed', 'template_failed']:
                    # Reset status
                    form_data['status'] = 'pending'
                    if 'error' in form_data:
                        del form_data['error']
                    
                    # Try again
                    pdf_path = self.download_form(form_data)
                    if pdf_path:
                        self.create_template(form_data, pdf_path)
                    
                    self.save_registry()
                    time.sleep(2)


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    command = sys.argv[1]
    scraper = FormScraper()
    
    if command == "scrape-all":
        scraper.scrape_all()
    
    elif command == "scrape":
        if len(sys.argv) < 3:
            print("Usage: python form_scraper.py scrape <category>")
            print(f"Categories: {', '.join(scraper.registry.keys())}")
            return
        category = sys.argv[2]
        scraper.scrape_category(category)
    
    elif command == "status":
        scraper.show_status()
    
    elif command == "retry-failed":
        scraper.retry_failed()
    
    else:
        print(f"Unknown command: {command}")
        print(__doc__)


if __name__ == "__main__":
    main()

