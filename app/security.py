
import os
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from app.database import users

#Settings used to sign and verify JWT tokens
SECRET_KEY = os.getenv("JWT_SECRET", "development-secret")
ALGORITHM = "HS256"

password_context = CryptContext( #Creates the password-hashing configuration.
    schemes=["bcrypt"], #Selects bcrypt as the password-hashing method
    deprecated="auto"
)

#Reads the bearer token from a request-helper that reads the token.
oauth_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

#Converts a password into a hash before storage
def hash_password(password: str):
    return password_context.hash(password)


#Checks entered password against stored hash
def verify_password(password: str, hashed: str):
    return password_context.verify(password, hashed)


#Creates a JWT valid for 12 hours
def create_token(user_id: str, org_id: str):
    expiry = datetime.now(timezone.utc) + timedelta(hours=12)

  #Starts a Python dictionary containing token information.
    payload = {
        "sub": user_id,
        "org_id": org_id,
        "exp": expiry
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


#Decodes token and finds the corresponding user in MongoDB
def get_current_user(token: str = Depends(oauth_scheme)):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user = users.find_one({
            "_id": payload["sub"],
            "org_id": payload["org_id"]
        })

    except (JWTError, KeyError): #Handles an invalid JWT or a missing required token field.
        user = None

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired login"
        )

    return user
