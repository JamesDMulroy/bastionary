**Bastionary Server**
================

### Overview

Bastionary is a software system for managing licenses and subscriptions.

### Integration

#### Overview

To integrate Bastionary into your system, follow these steps:

1.  **Get the API Key**: Get a Bastionary API key by contacting support@example.com
2.  **Install the SDK**: Install the Bastionary SDK using pip:

    ```bash
pip install bastionary

3.  **Configure the API Key**: Set the API key in your system's configuration file:

    ```json
{
    "Bastionary": {
        "api_key": "YOUR_API_KEY_HERE"
    }
}

4.  **Create a Bastionary Client**: Create a new instance of the Bastionary client:

    ```python
from bastionary import Bastionary

client = Bastionary(api_key="YOUR_API_KEY_HERE")

### License Issuance

#### Overview

To issue a new license, follow these steps:

1.  **Create a new license**: Create a new license using the `issue_license` method:

    ```python
license = client.issue_license(
    product_name="Your Product Name",
    product_version="1.0.0",
    customer_email="customer@example.com",
    customer_name="Customer Name",
    license_type="basic"
)

2.  **Get the license details**: Get the details of the issued license:

    ```python
license_details = client.get_license_details(license_id=license.id)

#### Error Handling

*   If the license issuance fails, a `LicenseError` exception is raised.

#### Examples

*   Issue a new license:

    ```python
license = client.issue_license(
    product_name="My Product",
    product_version="1.0.0",
    customer_email="customer@example.com",
    customer_name="Customer Name",
    license_type="basic"
)

### License Renewal

#### Overview

To renew a license, follow these steps:

1.  **Get the license details**: Get the details of the license:

    ```python
license_details = client.get_license_details(license_id=license.id)

2.  **Renew the license**: Renew the license using the `renew_license` method:

    ```python
renewed_license = client.renew_license(license_id=license.id)

#### Error Handling

*   If the license renewal fails, a `LicenseError` exception is raised.

#### Examples

*   Renew a license:

    ```python
renewed_license = client.renew_license(license_id=license.id)

### Refund/Revoke

#### Overview

To refund or revoke a license, follow these steps:

1.  **Get the license details**: Get the details of the license:

    ```python
license_details = client.get_license_details(license_id=license.id)

2.  **Refund or revoke the license**: Refund or revoke the license using the `refund_license` or `revoke_license` method:

    ```python
refunded_license = client.refund_license(license_id=license.id)
revoked_license = client.revoke_license(license_id=license.id)

#### Error Handling

*   If the refund or revoke operation fails, a `LicenseError` exception is raised.

#### Examples

*   Refund a license:

    ```python
refunded_license = client.refund_license(license_id=license.id)

*   Revoke a license:

    ```python
revoked_license = client.revoke_license(license_id=license.id)

### API Endpoints

*   `GET /licenses/{license_id}`: Get the details of a license.
*   `POST /licenses/`: Issue a new license.
*   `POST /licenses/{license_id}/renew`: Renew a license.
*   `POST /licenses/{license_id}/refund`: Refund a license.
*   `POST /licenses/{license_id}/revoke`: Revoke a license.
