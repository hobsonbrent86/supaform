"""
Supabase Authentication Module
Handles user authentication, token validation, and protected routes
"""
import os
from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from supabase import create_client, Client
from dotenv import load_dotenv
import logging
import jwt

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")

# Initialize Supabase clients
supabase_client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

# Security scheme
security = HTTPBearer()


class AuthService:
    """Supabase Authentication Service"""
    
    def __init__(self):
        self.client = supabase_client
        self.admin = supabase_admin
    
    async def sign_up(self, email: str, password: str, user_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Sign up a new user with email and password.
        
        Args:
            email: User's email address
            password: User's password (min 6 characters)
            user_metadata: Optional additional user data (e.g., name)
            
        Returns:
            Authentication response with user and session
        """
        try:
            logger.info(f"Signing up user: {email}")
            
            # Sign up with Supabase Auth
            response = self.client.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": user_metadata or {}
                }
            })
            
            if response.user:
                logger.info(f"User signed up successfully: {response.user.id}")
                
                # Also create a record in the users table
                from database import db
                try:
                    await db.create_user(
                        email=email,
                        name=user_metadata.get("name") if user_metadata else None
                    )
                except Exception as e:
                    logger.warning(f"Could not create user record in database: {e}")
                
                return {
                    "user": {
                        "id": response.user.id,
                        "email": response.user.email,
                        "user_metadata": response.user.user_metadata
                    },
                    "session": {
                        "access_token": response.session.access_token if response.session else None,
                        "refresh_token": response.session.refresh_token if response.session else None,
                        "expires_at": response.session.expires_at if response.session else None
                    } if response.session else None,
                    "message": "User created successfully. Please check your email to verify your account." if not response.session else "User created and logged in successfully."
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Failed to create user"
                )
                
        except Exception as e:
            logger.error(f"Sign up error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
    
    async def sign_in(self, email: str, password: str) -> Dict[str, Any]:
        """
        Sign in an existing user.
        
        Args:
            email: User's email address
            password: User's password
            
        Returns:
            Authentication response with user and session
        """
        try:
            logger.info(f"Signing in user: {email}")
            
            response = self.client.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            
            if response.user and response.session:
                logger.info(f"User signed in successfully: {response.user.id}")
                return {
                    "user": {
                        "id": response.user.id,
                        "email": response.user.email,
                        "user_metadata": response.user.user_metadata
                    },
                    "session": {
                        "access_token": response.session.access_token,
                        "refresh_token": response.session.refresh_token,
                        "expires_at": response.session.expires_at,
                        "token_type": "Bearer"
                    }
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials"
                )
                
        except Exception as e:
            logger.error(f"Sign in error: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
    
    async def sign_out(self, access_token: str) -> Dict[str, str]:
        """
        Sign out the current user.
        
        Args:
            access_token: User's JWT access token
            
        Returns:
            Success message
        """
        try:
            # Set the session
            self.client.auth.set_session(access_token)
            
            # Sign out
            self.client.auth.sign_out()
            
            logger.info("User signed out successfully")
            return {"message": "Signed out successfully"}
            
        except Exception as e:
            logger.error(f"Sign out error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
    
    async def get_user_from_token(self, token: str) -> Dict[str, Any]:
        """
        Get user information from JWT token.
        
        Args:
            token: JWT access token
            
        Returns:
            User information including role from database
        """
        try:
            # Get user from token
            response = self.client.auth.get_user(token)
            
            if response.user:
                user_info = {
                    "id": response.user.id,
                    "email": response.user.email,
                    "user_metadata": response.user.user_metadata,
                    "created_at": response.user.created_at,
                    "role": "user"  # Default role
                }
                
                # Fetch role from database
                try:
                    from database import db
                    result = db.client.table("users").select("role").eq("id", response.user.id).execute()
                    if result and result.data and len(result.data) > 0:
                        user_info["role"] = result.data[0].get("role", "user")
                except Exception as e:
                    logger.error(f"Error fetching user role: {e}")
                    # Continue with default role
                
                return user_info
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired token"
                )
                
        except Exception as e:
            logger.error(f"Token validation error: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token"
            )
    
    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """
        Refresh an expired access token.
        
        Args:
            refresh_token: Refresh token
            
        Returns:
            New session with access token
        """
        try:
            response = self.client.auth.refresh_session(refresh_token)
            
            if response.session:
                return {
                    "access_token": response.session.access_token,
                    "refresh_token": response.session.refresh_token,
                    "expires_at": response.session.expires_at,
                    "token_type": "Bearer"
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token"
                )
                
        except Exception as e:
            logger.error(f"Token refresh error: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Failed to refresh token"
            )
    
    async def reset_password_email(self, email: str) -> Dict[str, str]:
        """
        Send password reset email.
        
        Args:
            email: User's email address
            
        Returns:
            Success message
        """
        try:
            self.client.auth.reset_password_email(email)
            return {"message": "Password reset email sent. Please check your inbox."}
            
        except Exception as e:
            logger.error(f"Password reset error: {e}")
            # Don't reveal if email exists or not for security
            return {"message": "If the email exists, a password reset link has been sent."}
    
    async def update_user(self, token: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update user information.
        
        Args:
            token: User's JWT access token
            updates: Dictionary with fields to update (email, password, user_metadata)
            
        Returns:
            Updated user information
        """
        try:
            # Set the session
            self.client.auth.set_session(token)
            
            # Update user
            response = self.client.auth.update_user(updates)
            
            if response.user:
                return {
                    "id": response.user.id,
                    "email": response.user.email,
                    "user_metadata": response.user.user_metadata
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Failed to update user"
                )
                
        except Exception as e:
            logger.error(f"User update error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )


# Global auth service instance
auth_service = AuthService()


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """
    Dependency to get the current authenticated user from JWT token.
    Use this to protect routes that require authentication.
    
    Usage:
        @app.get("/protected")
        async def protected_route(current_user = Depends(get_current_user)):
            return {"user_id": current_user["id"]}
    """
    token = credentials.credentials
    return await auth_service.get_user_from_token(token)


async def get_optional_user(authorization: Optional[str] = Header(None)) -> Optional[Dict[str, Any]]:
    """
    Dependency to get the current user if authenticated, None otherwise.
    Use this for routes that can work with or without authentication.
    
    Usage:
        @app.get("/optional")
        async def optional_route(current_user = Depends(get_optional_user)):
            if current_user:
                return {"message": f"Hello {current_user['email']}"}
            return {"message": "Hello guest"}
    """
    if not authorization or not authorization.startswith("Bearer "):
        return None
    
    token = authorization.replace("Bearer ", "")
    try:
        return await auth_service.get_user_from_token(token)
    except:
        return None


def require_auth(func):
    """
    Decorator to require authentication for a route.
    
    Usage:
        @app.get("/protected")
        @require_auth
        async def protected_route(current_user: dict):
            return {"user_id": current_user["id"]}
    """
    async def wrapper(*args, **kwargs):
        current_user = kwargs.get("current_user")
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required"
            )
        return await func(*args, **kwargs)
    return wrapper


async def get_admin_user(current_user: dict = Depends(get_current_user)) -> dict:
    """
    Dependency to require admin role.
    
    Usage:
        @app.get("/admin/something")
        async def admin_route(admin_user: dict = Depends(get_admin_user)):
            return {"message": "Admin only"}
    """
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    
    # Check if user has admin role
    from database import db
    try:
        result = db.client.table("users").select("role").eq("id", current_user["id"]).execute()
        
        if not result or not result.data:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Admin privileges required"
            )
        
        user_role = result.data[0].get("role", "user")
        
        if user_role not in ["admin", "superadmin"]:
            logger.warning(f"Non-admin user {current_user['email']} attempted to access admin endpoint")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Admin privileges required"
            )
        
        # Add role to user dict
        current_user["role"] = user_role
        return current_user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking admin status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error verifying admin status"
        )


async def log_admin_action(
    user_id: str,
    action: str,
    resource_type: str = None,
    resource_id: str = None,
    details: dict = None
):
    """
    Log admin activity for audit trail
    """
    from database import db
    try:
        # Insert into admin_activity table directly
        db.client.table("admin_activity").insert({
            "user_id": user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details
        }).execute()
    except Exception as e:
        logger.error(f"Error logging admin activity: {str(e)}")


