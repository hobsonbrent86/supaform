#!/usr/bin/env python3
"""
Quick script to set a user as admin
"""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

def set_admin(email: str, role: str = "superadmin"):
    """Set a user as admin by email"""
    try:
        # Find user
        result = client.table("users").select("*").eq("email", email).execute()
        
        if not result.data:
            print(f"❌ User not found: {email}")
            print(f"   Make sure the user has signed up first!")
            return False
        
        user = result.data[0]
        user_id = user["id"]
        current_role = user.get("role", "user")
        
        print(f"📧 Found user: {email}")
        print(f"   Current role: {current_role}")
        
        # Update role
        update_result = client.table("users").update({"role": role}).eq("id", user_id).execute()
        
        if update_result.data:
            print(f"✅ Updated to: {role}")
            return True
        else:
            print(f"❌ Failed to update role")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python set_admin.py <email> [role]")
        print("Example: python set_admin.py brent@wytebox.ai superadmin")
        sys.exit(1)
    
    email = sys.argv[1]
    role = sys.argv[2] if len(sys.argv) > 2 else "superadmin"
    
    print(f"\n🔧 Setting {email} as {role}...\n")
    
    if set_admin(email, role):
        print(f"\n🎉 Success! {email} is now a {role}")
        print(f"   Log out and back in to see admin features")
    else:
        print(f"\n❌ Failed to set admin role")












