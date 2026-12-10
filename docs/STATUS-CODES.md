# HTTP Status Codes

The following table outlines the HTTP status codes returned by the API, along with their usage and response body shape.

## 200: OK

*   **Description**: The server has successfully processed the request.
*   **Response Body**: JSON object with the requested data.

## 201: Created

*   **Description**: The server has created a new resource.
*   **Response Body**: JSON object with the new resource's details.

## 202: Accepted

*   **Description**: The server has accepted the request but has not yet processed it.
*   **Response Body**: JSON object with the accepted request details.

## 404: Not Found

*   **Description**: The server cannot find the requested resource.
*   **Response Body**: JSON object with an error message.

## 500: Internal Server Error

*   **Description**: The server has encountered an internal error while processing the request.
*   **Response Body**: JSON object with an error message.

Note: This table only includes the requested codes and does not cover all possible status codes.
