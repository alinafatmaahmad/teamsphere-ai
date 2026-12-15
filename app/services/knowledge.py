
import os
from pathlib import Path
from uuid import uuid4

import chromadb
import fitz #Extracts text from PDFs
from docx import Document as WordDocument
from sentence_transformers import SentenceTransformer

# Connect to ChromaDB
chroma_client = chromadb.PersistentClient(
    path=os.getenv("CHROMA_PATH", "./chroma_data")
)

collection = chroma_client.get_or_create_collection(
    name="team_documents"
)

# Load embedding model only when required
model = None


def get_model():
#Defines a function that returns the embedding model.    

    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")

    return model


# STEP 1: Extract text from uploaded file
def extract_text(file_path: str): #a function that receives the file path.

    extension = Path(file_path).suffix.lower()

    if extension == ".pdf":
        with fitz.open(file_path) as pdf:
            return "\n".join(
                page.get_text() for page in pdf
            )

    if extension == ".docx":
        doc = WordDocument(file_path)

        return "\n".join( #Joins text from all paragraphs.
            paragraph.text for paragraph in doc.paragraphs
        )

    if extension == ".txt":
        return Path(file_path).read_text(
            encoding="utf-8",
            errors="ignore"
        )

    raise ValueError("Unsupported file type")


# STEP 2: Split text into chunks
def split_into_chunks(
    text, #Receives extracted text.
    chunk_size=700,
    overlap=100
):

    clean_text = " ".join(text.split())

    chunks = []
    start = 0

    while start < len(clean_text):

        end = start + chunk_size

        chunk = clean_text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start += chunk_size - overlap #Moves the starting position forward by 600 characters.

    return chunks


# STEP 3: Process uploaded document
def process_document( #Receives the saved file path.
    file_path,
    document_id,
    org_id,
    file_name
):
#Imports the MongoDB documents collection inside this function.
    from app.database import documents

    try:
        # Extract text
        text = extract_text(file_path)

        # Create chunks
        chunks = split_into_chunks(text)

        if not chunks:
            raise ValueError("No readable text found")

        # Convert chunks into embeddings
        embeddings = get_model().encode(chunks).tolist()

        # Generate unique IDs
        ids = [str(uuid4()) for _ in chunks]

        # Store metadata
        metadata = [
            {
                "org_id": org_id,
                "document_id": document_id,
                "file_name": file_name,
                "chunk_number": i
            }
            for i in range(len(chunks))
        ]

        # Store in ChromaDB
        collection.add(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadata
        )

        # Update MongoDB status
        documents.update_one(
            {
                "_id": document_id,
                "org_id": org_id
            },
            {
                "$set": {
                    "status": "ready",
                    "chunk_count": len(chunks)
                }
            }
        )

    except Exception as error:

        documents.update_one(
            {
                "_id": document_id,
                "org_id": org_id
            },
            {
                "$set": {
                    "status": "failed",
                    "error": str(error)[:250]
                }
            }
        )


# STEP 4: Search relevant chunks
def retrieve_chunks(question, org_id, limit=4):

    # Convert user question into embedding
    query_vector = get_model().encode(
        [question]
    ).tolist()[0]

    # Search ChromaDB
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=limit,
        where={"org_id": org_id}
    )

    matches = []

    if results["documents"] and results["documents"][0]:

        for text, metadata in zip(
            results["documents"][0],
            results["metadatas"][0]
        ):

            matches.append({
                "text": text,
                **metadata
            })

    return matches
