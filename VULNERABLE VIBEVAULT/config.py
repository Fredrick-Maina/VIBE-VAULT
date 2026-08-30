import os

class Config:
    # HARDCODED SECRET - Vulnerability: Hardcoded Secrets in Source Code
    SECRET_KEY = "vibe_super_secret_jwt_key_987654321!"
    AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"
    AWS_SECRET_ACCESS_KEY = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
    DATABASE_URI = "sqlite:///vibevault.db"
    DEBUG = True
    ADMIN_PASSCODE = "VibeAdmin2026!Secured"
