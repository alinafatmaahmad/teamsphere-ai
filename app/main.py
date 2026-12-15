
from dotenv import load_dotenv

# Load environment settings first
load_dotenv()

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

#Imports authentication, documents and chat routes
from app.routers import auth, documents, chat

app = FastAPI(
    title="TeamSphere AI",
    version="1.0.0",
    description="Organization Knowledge Assistant"
)


@app.get("/health")
def health():
    return {"status": "healthy"}


# Connects the authentication,document,chat routes to the main application
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)


# Connect frontend files
app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)


@app.get("/")
def home():
    return FileResponse(
        "app/static/index.html"
    )
