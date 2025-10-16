"""
Script to verify Supabase database connection and check if tables exist
"""
import os
from supabase import create_client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

print(f"🔗 Connecting to Supabase at: {SUPABASE_URL}\n")

try:
    # Create Supabase client
    supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    print("✅ Successfully connected to Supabase!\n")
    
    # Try to query each table
    tables = ["users", "forms", "user_info"]
    
    for table in tables:
        try:
            result = supabase.table(table).select("*").limit(0).execute()
            print(f"✅ Table '{table}' exists and is accessible")
        except Exception as e:
            print(f"❌ Table '{table}' not found or not accessible")
            print(f"   Error: {str(e)}\n")
    
    print("\n" + "="*60)
    print("Database verification complete!")
    
except Exception as e:
    print(f"❌ Error connecting to Supabase: {e}")
    print("\nPlease check your .env file and make sure:")
    print("  - SUPABASE_URL is correct")
    print("  - SUPABASE_SERVICE_ROLE_KEY is correct")


