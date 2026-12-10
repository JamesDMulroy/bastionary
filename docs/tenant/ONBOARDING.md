# Bastionary
## Tenant Creation
### Overview

Bastionary is a platform for creating and managing tenants.

## Prerequisites

*   A valid API token (found in settings)
*   A valid URL (found in settings)

### Creating a Tenant

To create a tenant, send a `POST` request to `/tenants` with the following body:
```json
{
    "name": "Your Tenant Name",
    "description": "A brief description of the tenant"
}
### Sample Data

To create sample data for the tenant, send a `POST` request to `/tenants/{tenant_id}/sample-data` with the following body:
```json
{
    "users": [
        {
            "name": "John Doe",
            "email": "johndoe@example.com",
            "password": "password"
        }
    ]
}
### Default Settings

To get the default settings for the tenant, send a `GET` request to `/tenants/{tenant_id}/default-settings`.

### Demo Mode

To enter demo mode for the tenant, send a `POST` request to `/tenants/{tenant_id}/demo-mode`.

### Example Usage

Here's an example of creating a tenant, creating sample data, setting default settings, and entering demo mode:
```bash
# Create Tenant
curl -X POST \
    -H "Authorization: Bearer $BASTION_API_TOKEN" \
    http://YOUR_URL/tenants \
    -d '{
        "name": "Your Tenant Name",
        "description": "A brief description of the tenant"
    }'

# Create Sample Data
curl -X POST \
    -H "Authorization: Bearer $BASTION_API_TOKEN" \
    http://YOUR_URL/tenants/your_tenant_id/sample-data \
    -d '{
        "users": [
            {
                "name": "John Doe",
                "email": "johndoe@example.com",
                "password": "password"
            }
        ]
    }'

# Get Default Settings
curl -X GET \
    -H "Authorization: Bearer $BASTION_API_TOKEN" \
    http://YOUR_URL/tenants/your_tenant_id/default-settings

# Enter Demo Mode
curl -X POST \
    -H "Authorization: Bearer $BASTION_API_TOKEN" \
    http://YOUR_URL/tenants/your_tenant_id/demo-mode
Set the `BASTION_API_TOKEN` environment variable to your API token and replace `YOUR_URL` with your URL.
