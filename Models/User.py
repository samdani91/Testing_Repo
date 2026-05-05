from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    name: str = Field(...)
    email: EmailStr = Field(...)
    role: str = Field(...)

    @field_validator('role')
    def validate_role(cls,val):
        if val not in ['student','faculty']:
            raise ValueError('Role must be either student or faculty')
        return val
    
    @field_validator('name')
    def validate_name(cls,val):
        if not val.replace(" ","").isalpha():
            raise ValueError('Name must contain only alphabetic characters and spaces')
        return val.strip()


class UserCreate(UserBase):
    pass  # same fields for creation

class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None

class UserResponse(UserBase):
    id: str
    created_at: datetime
    updated_at: datetime
