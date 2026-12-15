
from pydantic import BaseModel, EmailStr, Field

#Validates name, email, password and organization name
class RegisterInput(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    email: EmailStr
    password: str = Field(min_length=8)
    organization_name: str = Field(
        min_length=2,
        max_length=80
    )

#Validates login email and password
class LoginInput(BaseModel):
    email: EmailStr
    password: str

#Accepts an organization invite code
class JoinInput(BaseModel):
    invite_code: str

#Accepts a question between 2 and 1,500 characters
class ChatInput(BaseModel):
    question: str = Field(
        min_length=2,
        max_length=1500
    )
