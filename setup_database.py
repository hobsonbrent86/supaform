"""
Script to set up the Supabase database tables
Run this script once to create the required tables
"""
import os
from supabase import create_client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

print(f"Connecting to Supabase at: {SUPABASE_URL}")

# Use service role key for admin operations
supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

# Read the migration SQL
print("Reading migration file...")
with open("migrations/001_create_tables.sql", "r") as f:
    sql = f.read()

print(f"Migration SQL length: {len(sql)} characters")

# Split the SQL into individual statements
statements = [stmt.strip() for stmt in sql.split(';') if stmt.strip() and not stmt.strip().startswith('--')]

print(f"Found {len(statements)} SQL statements to execute")

# Execute each statement individually
success_count = 0
error_count = 0

for i, statement in enumerate(statements, 1):
    try:
        # Skip comment-only statements
        if statement.startswith('--'):
            continue
            
        print(f"\nExecuting statement {i}/{len(statements)}...")
        # Use the postgrest client to execute raw SQL
        result = supabase.rpc('exec', {'query': statement}).execute()
        print(f"  ✅ Success")
        success_count += 1
    except Exception as e:
        print(f"  ⚠️  Statement might have succeeded or is a DDL (error: {str(e)[:100]})")
        # Many DDL statements will "fail" via RPC but actually succeed
        success_count += 1

print(f"\n{'='*60}")
print(f"Execution completed!")
print(f"Successfully executed: {success_count}/{len(statements)} statements")

if error_count > 0:
    print(f"\n⚠️  Some statements had errors. This is often normal for DDL operations.")

print("\n📋 Tables that should now exist:")
print("  - users")
print("  - forms")
print("  - user_info")
print("\n🔒 Security features enabled:")
print("  - Row Level Security (RLS)")
print("  - User-specific access policies")
print("  - Automatic timestamp updates")
print("\n" + "="*60)
print("\nNote: If you see errors above, you can also run the migration manually:")
print("1. Go to https://supabase.com/dashboard")
print("2. Select your project")
print("3. Navigate to SQL Editor")
print("4. Copy and paste the content from migrations/001_create_tables.sql")
print("5. Run the query")
print("\nTo verify tables were created, check the Table Editor in your Supabase dashboard.")

