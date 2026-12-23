import os
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.config import settings


security = HTTPBasic()


def verify_admin(
    credentials: HTTPBasicCredentials = Depends(security)
):

    expected_username = os.getenv(
        "SUPPORT_ADMIN_USERNAME", ""
    )

    expected_password = os.getenv(
        "SUPPORT_ADMIN_PASSWORD", ""
    )

    if not expected_username or not expected_password:

        raise HTTPException(
            status_code=503,
            detail="Staff authentication is not configured"
        )

    username_valid = secrets.compare_digest(
        credentials.username.encode("utf-8"),
        expected_username.encode("utf-8")
    )

    password_valid = secrets.compare_digest(
        credentials.password.encode("utf-8"),
        expected_password.encode("utf-8")
    )

    if not (username_valid and password_valid):

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid staff credentials",
            headers={"WWW-Authenticate": "Basic"}
        )

    return credentials.username