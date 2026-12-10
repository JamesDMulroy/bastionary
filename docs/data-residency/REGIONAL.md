**Supported Regions**
===============

Bastionary supports the following regions:

*   Europe
*   North America
*   South America
*   Asia
*   Africa
*   Australia
*   Oceania

**Default Region per Signup**
-----------------------

When a user signs up, their default region is set to `Europe` unless otherwise specified.

**Change Region Request Flow**
---------------------------

### Step 1: Send a PATCH request to `/users/me`
### Step 2: Include the `region` parameter in the request body with the desired region code
### Step 3: Bastionary will update the user's region to the new value
