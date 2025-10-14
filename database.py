"""
Supabase Database Configuration and Helper Functions
"""
import os
from typing import Optional, Dict, Any, List
from supabase import create_client, Client
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

# Initialize Supabase clients
supabase_anon: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
supabase_service: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY) if SUPABASE_SERVICE_KEY else supabase_anon


def get_client_with_auth(auth_token: Optional[str] = None) -> Client:
    """
    Get a Supabase client with authentication context.
    
    Args:
        auth_token: Optional JWT token from the user
        
    Returns:
        Supabase client with auth context
    """
    if auth_token:
        # Create a client with the user's auth token for RLS
        client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
        client.postgrest.auth(auth_token)
        return client
    return supabase_service  # Use service role key for non-auth operations


class Database:
    """Database helper class for Supabase operations"""
    
    def __init__(self):
        self.client = supabase_service  # Default to service client
        self.anon_client = supabase_anon
    
    # ===== USERS TABLE =====
    
    async def create_user(self, email: str, name: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a new user in the users table.
        
        Args:
            email: User's email address
            name: Optional user's name
            
        Returns:
            Created user record
        """
        try:
            data = {"email": email}
            if name:
                data["name"] = name
                
            result = self.client.table("users").insert(data).execute()
            logger.info(f"User created successfully: {email}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            raise
    
    async def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a user by ID.
        
        Args:
            user_id: UUID of the user
            
        Returns:
            User record or None
        """
        try:
            result = self.client.table("users").select("*").eq("id", user_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting user: {e}")
            raise
    
    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """
        Get a user by email address.
        
        Args:
            email: User's email address
            
        Returns:
            User record or None
        """
        try:
            result = self.client.table("users").select("*").eq("email", email).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting user by email: {e}")
            raise
    
    async def update_user(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update a user record.
        
        Args:
            user_id: UUID of the user
            data: Dictionary of fields to update
            
        Returns:
            Updated user record
        """
        try:
            result = self.client.table("users").update(data).eq("id", user_id).execute()
            logger.info(f"User updated successfully: {user_id}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating user: {e}")
            raise
    
    # ===== FORMS TABLE =====
    
    async def create_form(
        self,
        user_id: str,
        form_name: str,
        form_data: Dict[str, Any],
        original_file_url: Optional[str] = None,
        filled_file_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new form record.
        
        Args:
            user_id: UUID of the user who owns this form
            form_name: Name/title of the form
            form_data: JSON data containing the form fields and values
            original_file_url: URL to the original form image/PDF
            filled_file_url: URL to the filled form image/PDF
            
        Returns:
            Created form record
        """
        try:
            data = {
                "user_id": user_id,
                "form_name": form_name,
                "form_data": form_data,
                "original_file_url": original_file_url,
                "filled_file_url": filled_file_url
            }
            
            result = self.client.table("forms").insert(data).execute()
            logger.info(f"Form created successfully: {form_name}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating form: {e}")
            raise
    
    async def get_form(self, form_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a form by ID.
        
        Args:
            form_id: UUID of the form
            
        Returns:
            Form record or None
        """
        try:
            result = self.client.table("forms").select("*").eq("id", form_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting form: {e}")
            raise
    
    async def get_user_forms(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Get all forms for a specific user.
        
        Args:
            user_id: UUID of the user
            
        Returns:
            List of form records
        """
        try:
            result = self.client.table("forms").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting user forms: {e}")
            raise
    
    async def update_form(self, form_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update a form record.
        
        Args:
            form_id: UUID of the form
            data: Dictionary of fields to update
            
        Returns:
            Updated form record
        """
        try:
            result = self.client.table("forms").update(data).eq("id", form_id).execute()
            logger.info(f"Form updated successfully: {form_id}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating form: {e}")
            raise
    
    async def delete_form(self, form_id: str) -> bool:
        """
        Delete a form record.
        
        Args:
            form_id: UUID of the form
            
        Returns:
            True if successful
        """
        try:
            self.client.table("forms").delete().eq("id", form_id).execute()
            logger.info(f"Form deleted successfully: {form_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting form: {e}")
            raise
    
    # ===== USER_INFO TABLE =====
    
    async def create_user_info(
        self,
        user_id: str,
        field_name: str,
        field_value: str,
        category: Optional[str] = None,
        auth_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new user info field.
        
        Args:
            user_id: UUID of the user
            field_name: Name of the field (e.g., "first_name", "address", etc.)
            field_value: Value of the field
            category: Optional category for grouping (e.g., "personal", "contact", etc.)
            auth_token: Optional JWT token for RLS
            
        Returns:
            Created user_info record
        """
        try:
            data = {
                "user_id": user_id,
                "field_name": field_name,
                "field_value": field_value,
                "category": category
            }
            
            client = get_client_with_auth(auth_token)
            result = client.table("user_info").insert(data).execute()
            logger.info(f"User info created successfully: {field_name}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating user info: {e}")
            raise
    
    async def get_user_info(
        self,
        user_id: str,
        category: Optional[str] = None,
        auth_token: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all user info fields for a user, optionally filtered by category.
        
        Args:
            user_id: UUID of the user
            category: Optional category to filter by
            auth_token: Optional JWT token for RLS
            
        Returns:
            List of user_info records
        """
        try:
            client = get_client_with_auth(auth_token)
            query = client.table("user_info").select("*").eq("user_id", user_id)
            
            if category:
                query = query.eq("category", category)
            
            result = query.order("created_at", desc=True).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            raise
    
    async def get_user_info_by_field(
        self,
        user_id: str,
        field_name: str,
        auth_token: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get a specific user info field by name.
        
        Args:
            user_id: UUID of the user
            field_name: Name of the field
            auth_token: Optional JWT token for RLS
            
        Returns:
            User_info record or None
        """
        try:
            client = get_client_with_auth(auth_token)
            result = client.table("user_info").select("*").eq("user_id", user_id).eq("field_name", field_name).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting user info by field: {e}")
            raise
    
    async def update_user_info(
        self,
        info_id: str,
        field_value: str,
        category: Optional[str] = None,
        auth_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update a user info field.
        
        Args:
            info_id: UUID of the user_info record
            field_value: New value for the field
            category: Optional new category
            auth_token: Optional JWT token for RLS
            
        Returns:
            Updated user_info record
        """
        try:
            data = {"field_value": field_value}
            if category:
                data["category"] = category
            
            client = get_client_with_auth(auth_token)
            result = client.table("user_info").update(data).eq("id", info_id).execute()
            logger.info(f"User info updated successfully: {info_id}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating user info: {e}")
            raise
    
    async def upsert_user_info(
        self,
        user_id: str,
        field_name: str,
        field_value: str,
        category: Optional[str] = None,
        auth_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create or update a user info field (upsert operation).
        
        Args:
            user_id: UUID of the user
            field_name: Name of the field
            field_value: Value of the field
            category: Optional category
            auth_token: Optional JWT token for RLS
            
        Returns:
            User_info record
        """
        try:
            # Check if field exists
            existing = await self.get_user_info_by_field(user_id, field_name, auth_token)
            
            if existing:
                # Update existing
                return await self.update_user_info(existing["id"], field_value, category, auth_token)
            else:
                # Create new
                return await self.create_user_info(user_id, field_name, field_value, category, auth_token)
        except Exception as e:
            logger.error(f"Error upserting user info: {e}")
            raise
    
    async def delete_user_info(self, info_id: str) -> bool:
        """
        Delete a user info field.
        
        Args:
            info_id: UUID of the user_info record
            
        Returns:
            True if successful
        """
        try:
            self.client.table("user_info").delete().eq("id", info_id).execute()
            logger.info(f"User info deleted successfully: {info_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting user info: {e}")
            raise
    
    async def get_user_info_as_dict(
        self,
        user_id: str,
        auth_token: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Get all user info as a simple dictionary of field_name: field_value.
        Useful for filling forms.
        
        Args:
            user_id: UUID of the user
            auth_token: Optional JWT token for RLS
            
        Returns:
            Dictionary of field names to values
        """
        try:
            info_list = await self.get_user_info(user_id, auth_token=auth_token)
            return {item["field_name"]: item["field_value"] for item in info_list}
        except Exception as e:
            logger.error(f"Error getting user info as dict: {e}")
            raise
    
    # ===== FIELDS TABLE =====
    
    async def get_all_fields(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """
        Get all fields from the fields table.
        
        Args:
            active_only: Only return active fields
            
        Returns:
            List of field records
        """
        try:
            query = self.client.table("fields").select("*")
            if active_only:
                query = query.eq("is_active", True)
            
            result = query.order("category", desc=False).order("canonical_name", desc=False).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting fields: {e}")
            raise
    
    async def get_field_by_canonical_name(self, canonical_name: str) -> Optional[Dict[str, Any]]:
        """
        Get a field by its canonical name.
        
        Args:
            canonical_name: The canonical name (e.g., "applicant.first_name")
            
        Returns:
            Field record or None
        """
        try:
            result = self.client.table("fields").select("*").eq("canonical_name", canonical_name).eq("is_active", True).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting field by canonical name: {e}")
            raise
    
    async def get_fields_by_category(self, category: str) -> List[Dict[str, Any]]:
        """
        Get all fields in a specific category.
        
        Args:
            category: Category name (e.g., "applicant", "spouse", "employment")
            
        Returns:
            List of field records
        """
        try:
            result = self.client.table("fields").select("*").eq("category", category).eq("is_active", True).order("canonical_name", desc=False).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting fields by category: {e}")
            raise
    
    async def create_field(
        self,
        canonical_name: str,
        display_name: str,
        category: str,
        field_type: str,
        aliases: List[str],
        description: Optional[str] = None,
        confidence: float = 1.0
    ) -> Dict[str, Any]:
        """
        Create a new field.
        
        Args:
            canonical_name: Canonical name (e.g., "applicant.passport_country")
            display_name: Human-readable display name
            category: Category name
            field_type: Field type (text, date, phone, email, address, etc)
            aliases: List of aliases/variations
            description: Optional description
            confidence: Confidence score (0-1)
            
        Returns:
            Created field record
        """
        try:
            data = {
                "canonical_name": canonical_name,
                "display_name": display_name,
                "category": category,
                "field_type": field_type,
                "aliases": aliases,
                "description": description,
                "confidence": confidence,
                "is_active": True,
                "usage_count": 0
            }
            
            result = self.client.table("fields").insert(data).execute()
            logger.info(f"Field created successfully: {canonical_name}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating field: {e}")
            raise
    
    async def update_field_aliases(
        self,
        field_id: str,
        aliases: List[str]
    ) -> Dict[str, Any]:
        """
        Update the aliases for a field.
        
        Args:
            field_id: UUID of the field
            aliases: New list of aliases
            
        Returns:
            Updated field record
        """
        try:
            result = self.client.table("fields").update({"aliases": aliases}).eq("id", field_id).execute()
            logger.info(f"Field aliases updated successfully: {field_id}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating field aliases: {e}")
            raise
    
    async def increment_field_usage(self, field_id: str) -> None:
        """
        Increment the usage count for a field.
        
        Args:
            field_id: UUID of the field
        """
        try:
            self.client.rpc("increment_field_usage", {"field_id": field_id}).execute()
        except Exception as e:
            logger.error(f"Error incrementing field usage: {e}")
            # Non-critical, don't raise
    
    # ===== FIELD DISCOVERIES TABLE =====
    
    async def create_field_discovery(
        self,
        detected_label: str,
        mapped_field_id: Optional[str] = None,
        form_id: Optional[str] = None,
        user_id: Optional[str] = None,
        mapping_confidence: Optional[float] = None,
        mapping_method: Optional[str] = None,
        is_verified: bool = False
    ) -> Dict[str, Any]:
        """
        Track a field discovery.
        
        Args:
            detected_label: The label detected from the form
            mapped_field_id: UUID of the mapped field (if mapped)
            form_id: UUID of the form (if applicable)
            user_id: UUID of the user (if applicable)
            mapping_confidence: Confidence score (0-1)
            mapping_method: Method used for mapping
            is_verified: Whether mapping was verified
            
        Returns:
            Created discovery record
        """
        try:
            data = {
                "detected_label": detected_label,
                "mapped_field_id": mapped_field_id,
                "form_id": form_id,
                "user_id": user_id,
                "mapping_confidence": mapping_confidence,
                "mapping_method": mapping_method,
                "is_verified": is_verified
            }
            
            result = self.client.table("field_discoveries").insert(data).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating field discovery: {e}")
            # Non-critical, don't raise
            return None
    
    async def get_unmapped_discoveries(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get unmapped field discoveries for review.
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of unmapped discovery records
        """
        try:
            result = self.client.rpc("get_unmapped_discoveries", {"p_limit": limit}).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting unmapped discoveries: {e}")
            raise
    
    async def get_top_fields(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get most frequently used fields.
        
        Args:
            limit: Maximum number of results
            
        Returns:
            List of top field records
        """
        try:
            result = self.client.rpc("get_top_fields", {"p_limit": limit}).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting top fields: {e}")
            raise


# Global database instance
db = Database()

