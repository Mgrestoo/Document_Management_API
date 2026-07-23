from pydantic import BaseModel
from datetime import datetime

class RenameDocumentRequest(BaseModel):
    filename: str

class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    
class LoginRequest(BaseModel):
    email: str
    password: str    
    

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    hashed_password: str
    created_at: datetime    
    
class DocumentResponse(BaseModel):
    id: int
    filename: str    