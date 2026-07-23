import uuid
import shutil
import logging
from pathlib import Path

from config import (
    UPLOAD_DIR,
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE,
    MAX_FILENAME_LENGTH,
    ALLOWED_CONTENT_TYPES,
)
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.exc import IntegrityError
from schemas import RegisterRequest, LoginRequest,DocumentResponse,RenameDocumentRequest
from auth import password_hasher, create_access_token, get_current_user
from models import User, Document
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import SessionLocal

app = FastAPI()

@app.post("/register", status_code=201)
def register(request: RegisterRequest):
    
    hashed_password = password_hasher.hash(request.password)
    
    user = User(
        username=request.username,
        email=request.email,
        hashed_password=hashed_password
    )
    
    with SessionLocal() as db:
        db.add(user)
        
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Username or email already exists"
            )
        db.refresh(user)
        
    return {
        'message': 'User registered succesfully'
    }
    
@app.post('/login',status_code=200)
def login(request: LoginRequest):
    
    with SessionLocal() as db:
        statement = select(User).where(User.email == request.email)
        result = db.execute(statement)
            
        user = result.scalar_one_or_none()
        
        if user is None:
            raise HTTPException(
                status_code=401,
                detail='Invalid email or password'
            )
        
        if not password_hasher.verify(
            request.password,
            user.hashed_password
        ):
            raise HTTPException(
                status_code=401,
                detail='Invalid email or password'
            )
            
        token = create_access_token(user.email)
        
        return {
            "access_token": token,
            "token_type": 'bearer'
        }    

@app.post('/documents/upload')
def upload_document(file: UploadFile = File(description='Read from the UploadFile'), current_user: User = Depends(get_current_user)):
    
    upload_dir = Path('uploads')
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    original_filename = file.filename
    original_filename = original_filename.strip()
    
    if not original_filename:
        raise HTTPException(
            status_code=400,
            detail='Filename is required'
        )
    
    if len(original_filename) > MAX_FILENAME_LENGTH:
        raise HTTPException(
            status_code=400,
            detail='The filename is too long'
        )
    

    path = Path(original_filename)
    extension = path.suffix.lower()
    
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail='Unsupported filetype'
        )
    
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail='Unsupported content type'
        ) 
        
    file.file.seek(0,2)
    file_size = file.file.tell()
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail='The file is too big'
        )  
    
    file.file.seek()        

    stored_filename = f"{uuid.uuid4()}{extension}"

    file_path = upload_dir / stored_filename
    
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    document = Document(
        original_filename = original_filename,
        stored_filename = stored_filename,
        owner_id=current_user.id
    )    
    
    with SessionLocal() as db:
        db.add(document)
        try:
            db.commit()
            db.refresh(document) 
            
        except Exception:
            db.rollback()
            file_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=500,
                detail='Could not save document'
            )
        
           
        
    return {
    "id": document.id,
    "filename": document.original_filename,
    "uploaded_by": current_user.username
}  

@app.get('/documents', response_model=list[DocumentResponse])
def retreive_documents(current_user: User= Depends(get_current_user)):
    
    with SessionLocal() as db:
        
        statement = select(Document).where(Document.owner_id == current_user.id)
        result = db.execute(statement)
        documents = result.scalars().all()
        
        
    return [DocumentResponse(
        id=document.id,
        filename=document.original_filename
    ) for document in documents] 
        
@app.get('/documents/{document_id}/download')
def download_document(document_id: int,current_user: User = Depends(get_current_user)):
    
    with SessionLocal() as db:
        statement = select(Document).where(Document.id == document_id)  
        result = db.execute(statement)
        document = result.scalar_one_or_none()
        
    if document is None:
        raise HTTPException(
            status_code=404,
            detail='Document not found'
        )    
    
    if document.owner_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail='You are not allowed to access this document'
        )
    
    file_path = Path('uploads') / document.stored_filename   
    
    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail='The document does not exist'
        )
    
    return FileResponse(
        path=file_path,
        filename=document.original_filename
    )   
 
@app.delete('/documents/{document_id}')
def delete_document(document_id: int, current_user: User = Depends(get_current_user)):
    
    with SessionLocal() as db:
        statement = select(Document).where(Document.id == document_id)
        result = db.execute(statement)
        document = result.scalar_one_or_none()
        
        if document is None:
            raise HTTPException(
                status_code=404,
                detail='The document does not exist'
            )
        
        if document.owner_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail='You are not allowed to access this document'
            )
            
        file_path = Path("uploads") / document.stored_filename  
        db.delete(document)
        
        db.commit()
        
    try:
        file_path.unlink()
    except FileNotFoundError:
        pass    
    except Exception:
        logging.exception("Failed to delete file %s",
                          file_path)    
        
    
    return {
        "message": "The file was deleted successfully"
    }     
 

@app.patch('/documents/{document_id}')  
def rename_filename(document_id: int, request: RenameDocumentRequest, current_user: User =  Depends(get_current_user)):
    with SessionLocal() as db:
        statement = select(Document).where(Document.id == document_id)
        result = db.execute(statement)
        document = result.scalar_one_or_none()
        
        if document is None:
            raise HTTPException(
                status_code=404,
                detail='The document does not exist'
            )
        
        if document.owner_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail='You are not allowed to access this document'
            )
        
        document.original_filename = request.filename
        
        db.commit()
        # except IntegrityError:
        #     raise HTTPException(
        #         status_code=409,
        #         detial='There is already a document with the name'
        #     )    
    
    return {
        "message": "The document is saved successfully",
        "filename": request.filename
    }
    
   
         
        
       
    
           
        
              