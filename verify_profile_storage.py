"""
Script to verify that profile data is being saved to Supabase user_info table.
Run this after saving profile data through the UI.
"""
import asyncio
from database import db

async def verify_profile_storage(user_email: str):
    """
    Verify that profile data is saved in user_info table.
    
    Args:
        user_email: Email of the user to check
    """
    print(f"🔍 Checking profile data for: {user_email}")
    print("=" * 60)
    
    # Get user
    user = await db.get_user_by_email(user_email)
    if not user:
        print(f"❌ User not found: {user_email}")
        return
    
    user_id = user["id"]
    print(f"✅ Found user: {user['name'] or user['email']}")
    print(f"   User ID: {user_id}")
    print()
    
    # Get all profile fields
    profile_fields = await db.get_user_info(user_id)
    
    if not profile_fields:
        print("⚠️  No profile data found for this user")
        print("   User needs to fill out their profile at /static/profile.html")
        return
    
    print(f"✅ Found {len(profile_fields)} profile fields in user_info table:")
    print()
    
    # Group by category
    by_category = {}
    for field in profile_fields:
        category = field.get("category") or "uncategorized"
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(field)
    
    # Display by category
    for category, fields in sorted(by_category.items()):
        print(f"📁 {category.upper()}")
        for field in fields:
            field_name = field["field_name"]
            field_value = field["field_value"]
            # Truncate long values
            display_value = field_value if len(field_value) <= 40 else field_value[:37] + "..."
            print(f"   • {field_name}: {display_value}")
        print()
    
    # Get as dictionary (for form filling)
    profile_dict = await db.get_user_info_as_dict(user_id)
    print("=" * 60)
    print(f"📋 Profile Dictionary (for form auto-fill):")
    print(f"   {len(profile_dict)} fields available")
    print()
    print("   Sample fields:")
    for i, (key, value) in enumerate(list(profile_dict.items())[:5]):
        print(f"   • {key}: {value}")
    if len(profile_dict) > 5:
        print(f"   ... and {len(profile_dict) - 5} more")
    print()
    print("✅ Profile data is correctly stored in Supabase user_info table!")


async def main():
    """Main function"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python verify_profile_storage.py <user_email>")
        print("Example: python verify_profile_storage.py john@example.com")
        return
    
    user_email = sys.argv[1]
    await verify_profile_storage(user_email)


if __name__ == "__main__":
    asyncio.run(main())


