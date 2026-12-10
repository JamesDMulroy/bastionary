# SAML 2.0 Single Sign-On (SSO)
================================

## Table of Contents
-----------------

1. [Overview](#overview)
2. [SAML 2.0 Configuration](#SAML-20-Configuration)
3. [JIT Provisioning](#JIT-Provisioning)
4. [Role Mapping](#Role-Mapping)

### Overview
-----------

This document outlines the configuration and usage of SAML 2.0 Single Sign-On (SSO) for Bastionary. SAML 2.0 is an XML-based standard for exchanging security information between Identity Providers (IdP) and Service Providers (SP).

### SAML 2.0 Configuration
------------------------

To configure SAML 2.0 for Bastionary, follow these steps:

### Step 1: Generate Metadata
-------------------------

*   Create a new file called `metadata.xml` in the `docs/security/SAML-2.0` directory with the following content:
    ```xml
    <?xml version="1.0" encoding="UTF-8"?>
    <md:metadata xmlns:md="urn:oasis:names:tc:d1:1:metadata-10">
        <md:entityId>YOUR_ENTITY_ID</md:entityId>
        <md:SPName>Bastionary</md:SPName>
        <md:Description>Bastionary SAML 2.0 Configuration</md:Description>
    </md:metadata>
    ```

    Replace `YOUR_ENTITY_ID` with your Entity ID.

### Step 2: Configure IdP
-------------------------

*   Configure the Identity Provider (IdP) to use the generated `metadata.xml` file.
*   The IdP will need to know the location of the `metadata.xml` file.

### Step 3: Configure Bastionary
------------------------------

*   Create a new file called `saml_config.json` in the `docs/security/SAML-2.0` directory with the following content:
    ```json
    {
        "entityId": "YOUR_ENTITY_ID",
        "spName": "Bastionary",
        "spId": "YOUR_SP_ID",
        "acsUrl": "https://your_acs_url.com/acs"
    }
    ```

    Replace `YOUR_ENTITY_ID`, `YOUR_SP_ID`, and `YOUR_ACS_URL` with your actual values.

### Step 4: Configure Role Mapping
------------------------------

*   Create a new file called `role_mapping.json` in the `docs/security/SAML-2.0` directory with the following content:
    ```json
    {
        "roles": [
            {
                "roleName": "ROLE_NAME",
                "roleType": "USER",
                "attributes": {
                    "attributeName": "ATTRIBUTE_NAME",
                    "attributeValue": "ATTRIBUTE_VALUE"
                }
            }
        ]
    }
    ```

    Replace `ROLE_NAME`, `ATTRIBUTE_NAME`, and `ATTRIBUTE_VALUE` with your actual values.

### Step 5: Test SAML 2.0
-------------------------

*   Use a SAML 2.0 client library to send a SAML 2.0 assertion to Bastionary's ACS URL.

### Step 6: Verify SAML 2.0
---------------------------

*   Verify that the SAML 2.0 assertion is correctly processed and mapped to the user's identity in Bastionary.

### JIT Provisioning
-----------------

*   When a new user is created or an existing user's attributes change, update the `role_mapping.json` file to reflect the new role and attribute mappings.

### Security Considerations
------------------------

*   Ensure that the `metadata.xml` file is kept secure and only accessible to authorized parties.
*   Ensure that the `acsUrl` in the `saml_config.json` file is secure and only accessible to authorized parties.

### Known Issues
--------------

*   There are known issues with the SAML 2.0 implementation in Bastionary.
*   Please report any issues to [support@example.com](mailto:support@example.com) for further assistance.

### Changelog
------------

*   Version 1.0 (YYYY-MM-DD): Initial release.
*   Version 1.1 (YYYY-MM-DD): Fix known issues with Role Mapping.
*   Version 1.2 (YYYY-MM-DD): Update Security Considerations section.
