from pwdlib import PasswordHash
from jose import jwt, JWTError
from datetime import datetime, timedelta
from fastapi.security import OAuth2PasswordBearer
from fastapi import Depends, HTTPException
from sqlalchemy import select
from config import SECRET_KEY
# from sqlalchemy.orm import Session

from database import SessionLocal
from models import User

password_hasher = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/login"
)


ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(email: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    payload = {
    'sub': email,
    'exp': expire
    }
    
    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM 
    )
    return token

def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        
        email = payload.get('sub')
        
        if email is None:
            raise HTTPException(
                status_code=401,
                detail='Invalid token'
            )
    
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail='Invalid token'
        )    
        
    with SessionLocal() as db:
        statement = select(User).where(User.email == email)
        
        result = db.execute(statement)
        user = result.scalar_one_or_none()
        
        if user is None:
            raise HTTPException(
                status_code=401,
                detail='User not found'
            )   
            
    return user             
    

