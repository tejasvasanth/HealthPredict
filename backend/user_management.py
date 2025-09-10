#!/usr/bin/env python3
"""
User Management System with Role-Based Access Control
Provides user authentication, authorization, and role management
"""

import asyncio
import asyncpg
import bcrypt
import jwt
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
import os
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)

class UserRole(str, Enum):
    """User roles with hierarchical permissions"""
    ADMIN = "admin"
    DOCTOR = "doctor"
    NURSE = "nurse"
    VIEWER = "viewer"

class Permission(str, Enum):
    """System permissions"""
    # Patient data permissions
    VIEW_PATIENT_DATA = "view_patient_data"
    EDIT_PATIENT_DATA = "edit_patient_data"
    DELETE_PATIENT_DATA = "delete_patient_data"
    
    # Prediction permissions
    GENERATE_PREDICTIONS = "generate_predictions"
    VIEW_PREDICTIONS = "view_predictions"
    
    # System permissions
    VIEW_ANALYTICS = "view_analytics"
    MANAGE_USERS = "manage_users"
    SYSTEM_BACKUP = "system_backup"
    VIEW_AUDIT_LOGS = "view_audit_logs"
    SYSTEM_CONFIG = "system_config"

# Role-Permission mapping
ROLE_PERMISSIONS = {
    UserRole.ADMIN: [
        Permission.VIEW_PATIENT_DATA,
        Permission.EDIT_PATIENT_DATA,
        Permission.DELETE_PATIENT_DATA,
        Permission.GENERATE_PREDICTIONS,
        Permission.VIEW_PREDICTIONS,
        Permission.VIEW_ANALYTICS,
        Permission.MANAGE_USERS,
        Permission.SYSTEM_BACKUP,
        Permission.VIEW_AUDIT_LOGS,
        Permission.SYSTEM_CONFIG
    ],
    UserRole.DOCTOR: [
        Permission.VIEW_PATIENT_DATA,
        Permission.EDIT_PATIENT_DATA,
        Permission.GENERATE_PREDICTIONS,
        Permission.VIEW_PREDICTIONS,
        Permission.VIEW_ANALYTICS
    ],
    UserRole.NURSE: [
        Permission.VIEW_PATIENT_DATA,
        Permission.EDIT_PATIENT_DATA,
        Permission.VIEW_PREDICTIONS
    ],
    UserRole.VIEWER: [
        Permission.VIEW_PATIENT_DATA,
        Permission.VIEW_PREDICTIONS
    ]
}

class User(BaseModel):
    """User model"""
    user_id: str = Field(..., min_length=1, max_length=50)
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$')
    full_name: str = Field(..., min_length=1, max_length=100)
    role: UserRole
    is_active: bool = True
    created_at: datetime
    last_login: Optional[datetime] = None
    department: Optional[str] = None

class CreateUserRequest(BaseModel):
    """Request model for creating a new user"""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$')
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=100)
    role: UserRole
    department: Optional[str] = None

class UpdateUserRequest(BaseModel):
    """Request model for updating user information"""
    email: Optional[str] = Field(None, pattern=r'^[\w\.-]+@[\w\.-]+\.\w+$')
    full_name: Optional[str] = Field(None, min_length=1, max_length=100)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    department: Optional[str] = None

class ChangePasswordRequest(BaseModel):
    """Request model for changing password"""
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)

class UserManager:
    """User management system"""
    
    def __init__(self, db_url: str, jwt_secret: str):
        self.db_url = db_url
        self.jwt_secret = jwt_secret
        self.jwt_algorithm = "HS256"
        self.token_expire_hours = 24
    
    async def get_db_connection(self):
        """Get database connection"""
        return await asyncpg.connect(self.db_url)
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    def generate_token(self, user_id: str, role: str) -> str:
        """Generate JWT token for user"""
        payload = {
            "sub": user_id,
            "role": role,
            "exp": datetime.utcnow() + timedelta(hours=self.token_expire_hours),
            "iat": datetime.utcnow()
        }
        return jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=[self.jwt_algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            raise ValueError("Token has expired")
        except jwt.InvalidTokenError:
            raise ValueError("Invalid token")
    
    def has_permission(self, user_role: UserRole, permission: Permission) -> bool:
        """Check if user role has specific permission"""
        return permission in ROLE_PERMISSIONS.get(user_role, [])
    
    async def create_user(self, user_data: CreateUserRequest) -> User:
        """Create a new user"""
        conn = await self.get_db_connection()
        try:
            # Check if username or email already exists
            existing = await conn.fetchrow(
                "SELECT user_id FROM users WHERE username = $1 OR email = $2",
                user_data.username, user_data.email
            )
            
            if existing:
                raise ValueError("Username or email already exists")
            
            # Hash password
            hashed_password = self.hash_password(user_data.password)
            
            # Generate user ID
            user_id = f"user_{int(datetime.utcnow().timestamp())}"
            
            # Insert user
            await conn.execute("""
                INSERT INTO users (user_id, username, email, password_hash, full_name, role, department, created_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """, user_id, user_data.username, user_data.email, hashed_password, 
                user_data.full_name, user_data.role.value, user_data.department, datetime.utcnow())
            
            return User(
                user_id=user_id,
                username=user_data.username,
                email=user_data.email,
                full_name=user_data.full_name,
                role=user_data.role,
                created_at=datetime.utcnow(),
                department=user_data.department
            )
            
        except Exception as e:
            logger.error(f"Failed to create user: {e}")
            raise
        finally:
            await conn.close()
    
    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user with username and password"""
        conn = await self.get_db_connection()
        try:
            user_row = await conn.fetchrow(
                "SELECT * FROM users WHERE username = $1 AND is_active = true",
                username
            )
            
            if not user_row:
                return None
            
            if not self.verify_password(password, user_row['password_hash']):
                return None
            
            # Update last login
            await conn.execute(
                "UPDATE users SET last_login = $1 WHERE user_id = $2",
                datetime.utcnow(), user_row['user_id']
            )
            
            return User(
                user_id=user_row['user_id'],
                username=user_row['username'],
                email=user_row['email'],
                full_name=user_row['full_name'],
                role=UserRole(user_row['role']),
                is_active=user_row['is_active'],
                created_at=user_row['created_at'],
                last_login=datetime.utcnow(),
                department=user_row['department']
            )
            
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return None
        finally:
            await conn.close()
    
    async def get_user(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        conn = await self.get_db_connection()
        try:
            user_row = await conn.fetchrow(
                "SELECT * FROM users WHERE user_id = $1",
                user_id
            )
            
            if not user_row:
                return None
            
            return User(
                user_id=user_row['user_id'],
                username=user_row['username'],
                email=user_row['email'],
                full_name=user_row['full_name'],
                role=UserRole(user_row['role']),
                is_active=user_row['is_active'],
                created_at=user_row['created_at'],
                last_login=user_row['last_login'],
                department=user_row['department']
            )
            
        except Exception as e:
            logger.error(f"Failed to get user: {e}")
            return None
        finally:
            await conn.close()
    
    async def update_user(self, user_id: str, update_data: UpdateUserRequest) -> Optional[User]:
        """Update user information"""
        conn = await self.get_db_connection()
        try:
            # Build update query dynamically
            update_fields = []
            values = []
            param_count = 1
            
            if update_data.email is not None:
                update_fields.append(f"email = ${param_count}")
                values.append(update_data.email)
                param_count += 1
            
            if update_data.full_name is not None:
                update_fields.append(f"full_name = ${param_count}")
                values.append(update_data.full_name)
                param_count += 1
            
            if update_data.role is not None:
                update_fields.append(f"role = ${param_count}")
                values.append(update_data.role.value)
                param_count += 1
            
            if update_data.is_active is not None:
                update_fields.append(f"is_active = ${param_count}")
                values.append(update_data.is_active)
                param_count += 1
            
            if update_data.department is not None:
                update_fields.append(f"department = ${param_count}")
                values.append(update_data.department)
                param_count += 1
            
            if not update_fields:
                # No fields to update
                return await self.get_user(user_id)
            
            values.append(user_id)
            query = f"UPDATE users SET {', '.join(update_fields)} WHERE user_id = ${param_count}"
            
            await conn.execute(query, *values)
            return await self.get_user(user_id)
            
        except Exception as e:
            logger.error(f"Failed to update user: {e}")
            raise
        finally:
            await conn.close()
    
    async def change_password(self, user_id: str, password_data: ChangePasswordRequest) -> bool:
        """Change user password"""
        conn = await self.get_db_connection()
        try:
            # Get current password hash
            user_row = await conn.fetchrow(
                "SELECT password_hash FROM users WHERE user_id = $1",
                user_id
            )
            
            if not user_row:
                return False
            
            # Verify current password
            if not self.verify_password(password_data.current_password, user_row['password_hash']):
                return False
            
            # Hash new password
            new_hash = self.hash_password(password_data.new_password)
            
            # Update password
            await conn.execute(
                "UPDATE users SET password_hash = $1 WHERE user_id = $2",
                new_hash, user_id
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to change password: {e}")
            return False
        finally:
            await conn.close()
    
    async def list_users(self, limit: int = 100, offset: int = 0) -> List[User]:
        """List all users"""
        conn = await self.get_db_connection()
        try:
            rows = await conn.fetch(
                "SELECT * FROM users ORDER BY created_at DESC LIMIT $1 OFFSET $2",
                limit, offset
            )
            
            return [
                User(
                    user_id=row['user_id'],
                    username=row['username'],
                    email=row['email'],
                    full_name=row['full_name'],
                    role=UserRole(row['role']),
                    is_active=row['is_active'],
                    created_at=row['created_at'],
                    last_login=row['last_login'],
                    department=row['department']
                )
                for row in rows
            ]
            
        except Exception as e:
            logger.error(f"Failed to list users: {e}")
            return []
        finally:
            await conn.close()
    
    async def delete_user(self, user_id: str) -> bool:
        """Delete user (soft delete by setting is_active to false)"""
        conn = await self.get_db_connection()
        try:
            result = await conn.execute(
                "UPDATE users SET is_active = false WHERE user_id = $1",
                user_id
            )
            return result == "UPDATE 1"
            
        except Exception as e:
            logger.error(f"Failed to delete user: {e}")
            return False
        finally:
            await conn.close()
    
    async def init_database(self):
        """Initialize user management database tables"""
        conn = await self.get_db_connection()
        try:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id VARCHAR(50) PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    full_name VARCHAR(100) NOT NULL,
                    role VARCHAR(20) NOT NULL,
                    is_active BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP,
                    department VARCHAR(50)
                );
                
                CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
                CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
                CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
            """)
            
            logger.info("User management database initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
        finally:
            await conn.close()

# Create user manager instance
ADMIN_DEFAULT_PASSWORD = os.getenv("ADMIN_DEFAULT_PASSWORD", "admin123456")

user_manager = UserManager(
    db_url=os.getenv("DATABASE_URL"),
    jwt_secret=os.getenv("JWT_SECRET_KEY")
)

# Dependency for checking permissions
def require_permission(permission: Permission):
    """Decorator factory for requiring specific permissions"""
    def permission_checker(token_payload: dict):
        user_role = UserRole(token_payload.get('role'))
        if not user_manager.has_permission(user_role, permission):
            raise ValueError(f"Insufficient permissions. Required: {permission.value}")
        return token_payload
    return permission_checker

# CLI functions for user management
async def create_admin_user():
    """Create initial admin user"""
    await user_manager.init_database()
    
    admin_request = CreateUserRequest(
        username="admin",
        email="admin@healthcare.com",
        password=ADMIN_DEFAULT_PASSWORD,  # Set from environment variable
        full_name="System Administrator",
        role=UserRole.ADMIN,
        department="IT"
    )
    
    try:
        admin_user = await user_manager.create_user(admin_request)
        print(f"Admin user created: {admin_user.username}")
        print("Please change the default password immediately!")
    except ValueError as e:
        print(f"Admin user may already exist: {e}")

if __name__ == "__main__":
    asyncio.run(create_admin_user())