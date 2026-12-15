
from uuid import uuid4 #generates unique ids

from fastapi import APIRouter, HTTPException, Depends

#Imports the input-validation classes from schemas.py
from app.database import users, organizations
from app.schemas import RegisterInput, LoginInput, JoinInput
from app.security import ( #Imports password, token and authentication functions from security.py
    hash_password,
    verify_password,
    create_token,
    get_current_user
)

router = APIRouter( #Creates a router to group related API endpoints.
    prefix="/auth", #add auth before evry route in this router
    tags=["Authentication"]
)


@router.post("/register")
def register(data: RegisterInput):

#Checks MongoDB to see whether this email already exists.
    if users.find_one({"email": data.email}):
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

#Generates a unique organization ID and converts it into text.
    org_id = str(uuid4())
    user_id = str(uuid4())
    invite_code = str(uuid4())[:8].upper()

#inserting a new organization record into MongoDB.
    organizations.insert_one({
        "_id": org_id,
        "name": data.organization_name,
        "invite_code": invite_code
    })
#Starts inserting a new user record into MongoDB.
    users.insert_one({
        "_id": user_id,
        "name": data.name,
        "email": data.email,
        "password": hash_password(data.password),
        "org_id": org_id,
        "role": "admin"
    })

    return {
        "message": "Account created",
        "invite_code": invite_code
    }


@router.post("/login")
def login(data: LoginInput):

    user = users.find_one({
        "email": data.email
    })

    if not user or not verify_password(
        data.password,
        user["password"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )

#Calls the token-creation function from security.pyS
    token = create_token(
        user["_id"],
        user["org_id"]
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "name": user["name"],
        "organization_id": user["org_id"]
    }


@router.post("/join")
def join_organization(
    data: JoinInput,#Receives the invitation code from the request.
    user=Depends(get_current_user) #Calls the authentication dependency to identify the logged-in user.
):

    organization = organizations.find_one({
        "invite_code": data.invite_code.upper()
    })

    if not organization:
        raise HTTPException(
            status_code=404,
            detail="Invite code not found"
        )

    users.update_one(#Updates one user record in MongoDB.
        {"_id": user["_id"]},#Finds the logged-in user by their ID
        { #MongoDB $set updates the specified fields.
            "$set": {
                "org_id": organization["_id"],
                "role": "member"
            }
        }
    )

    return {
        "message": "Organization joined. Please log in again."
    }
