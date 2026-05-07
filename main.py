from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.auth_router import router as auth_router
from api.user_router import router as user_router
from core.middleware import AuditLogMiddleware

app = FastAPI(
    title="User RBAC & JWT Auth API",
    description=(
        "Role-based access control with JWT bearer tokens, OTP email verification, "
        "bcrypt password hashing, and full audit logging."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(AuditLogMiddleware)

app.include_router(auth_router, prefix="/api/auth", tags=["Auth"])
app.include_router(user_router, prefix="/api/users", tags=["Users"])


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}
