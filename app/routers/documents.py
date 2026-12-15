
import os
from uuid import uuid4
from pathlib import Path #a tool for working with file paths,helps inspect file paths and extensions.

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Depends,
    HTTPException,
    BackgroundTasks
)

from app.database import documents
from app.security import get_current_user #Imports the function that identifies the logged-in user.
from app.services.knowledge import process_document #Imports the function that processes the uploaded file for RAG.

router = APIRouter( #Creates a router for document APIs.
    prefix="/documents",
    tags=["Documents"]
)

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads") #Gets the upload folder from settings; otherwise uses ./uploads.

ALLOWED = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user=Depends(get_current_user)#Gets the logged-in user through authentication.
):

    extension = Path(file.filename).suffix.lower()#Gets the uploaded filename's extension and converts it to lowercase.

    if extension not in ALLOWED:
        raise HTTPException(
            status_code=400,
            detail="Upload PDF, DOCX or TXT only"
        )

    content = await file.read()

    #Checks whether the file's byte count is larger than 10 MB.
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File must be 10 MB or smaller"
        )

    os.makedirs(UPLOAD_DIR, exist_ok=True)

    document_id = str(uuid4())
    safe_name = Path(file.filename).name

#Builds the saved file's path using the upload folder, document ID and extension.
    file_path = os.path.join(
        UPLOAD_DIR,
        f"{document_id}{extension}"
    )

    with open(file_path, "wb") as saved_file:
        saved_file.write(content)

    documents.insert_one({
        "_id": document_id,
        "file_name": safe_name,
        "org_id": user["org_id"],
        "uploaded_by": user["_id"],
        "status": "processing",
        "chunk_count": 0
    })

    background_tasks.add_task(
        process_document,
        file_path,
        document_id,
        user["org_id"],
        safe_name
    )

    return {
        "message": "Upload received",
        "document_id": document_id,
        "status": "processing"
    }


@router.get("/")
#list documents belonging to the logged-in user's organization.
def list_documents(user=Depends(get_current_user)):

#Searches MongoDB for documents belonging to that organization and selects only specified fields.
    items = documents.find(
        {"org_id": user["org_id"]},
        {
            "_id": 1,
            "file_name": 1,
            "status": 1,
            "chunk_count": 1,
            "error": 1
        }
    )
#Returns a Python list containing the document details.
    return [
        {
            "id": item["_id"],
            "file_name": item["file_name"],
            "status": item["status"],
            "chunk_count": item.get("chunk_count", 0),
            "error": item.get("error")
        }
        for item in items
    ]
