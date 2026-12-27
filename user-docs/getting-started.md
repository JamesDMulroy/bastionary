# Bastionary — Getting Started

## Overview
Bastionary is a self-hosted authentication, authorization, licensing, and audit backend.

## Quick Start

### Prerequisites
- Python 3.12+
- pip or uv

### Installation
```bash
cd app
pip install -r requirements.txt
```

### Development Mode
```bash
BASTION_DEBUG=1 python -m uvicorn main:app --port 8426 --reload
```

### API Documentation
Visit http://localhost:8426/docs for the full OpenAPI documentation.

## Core Features
- **Authentication**: JWT-based auth with refresh tokens, MFA, API keys
- **Licensing**: Generate and validate SF-XXXX-XXXX-XXXX license keys
- **Products**: Product catalog with versioning and downloads
- **Teams**: Team management with roles and permissions
- **Audit**: Full audit trail for every API call

## Environment Variables
| Variable | Required | Description |
|----------|----------|-------------|
| BASTION_JWT_SECRET | Yes (prod) | JWT signing key |
| BASTION_SUPERADMIN_PASSWORD | Yes (prod) | Initial superadmin password |
| BASTION_ENCRYPTION_KEY | Yes (prod) | Fernet key for encrypted fields and hook secrets |
| BASTION_DEBUG | No | Enable debug mode (insecure defaults) |
| DATABASE_URL | No | Database connection string (default: SQLite) |
