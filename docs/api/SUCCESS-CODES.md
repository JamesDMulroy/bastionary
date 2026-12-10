# 2xx Semantics

## 2xx Success Codes

2xx status codes are success codes that indicate that the action was performed successfully.

### 2.00x General Success Codes

* **2.00 Success**: The action was successfully performed. (e.g., `GET /users/:user_id` returns a user's data.)
* **2.01 Created**: A new resource was created. (e.g., `POST /users` creates a new user.)
* **2.02 Updated**: An existing resource was updated. (e.g., `PUT /users/:user_id` updates an existing user.)
* **2.03 Deleted**: A resource was deleted. (e.g., `DELETE /users/:user_id` deletes a user.)

### 2.04 Per-Route Choice

Some routes require additional information to be specified in the response body in order to be considered successful.

* **2.04 Created with Location**: The `Location` header is required for some routes to return the location of the newly created resource. (e.g., `POST /users` creates a new user and returns the location of the new user as a Location header.)
* **2.04 Created with Links**: Some routes may return additional links in the response body for the newly created resource. (e.g., `POST /users` creates a new user and returns links to the user's profile page.)
* **2.04 Updated with Location**: The `Location` header is required for some routes to return the location of the updated resource. (e.g., `PUT /users/:user_id` updates an existing user and returns the location of the updated user as a Location header.)
* **2.04 Updated with Links**: Some routes may return additional links in the response body for the updated resource. (e.g., `PUT /users/:user_id` updates an existing user and returns links to the user's profile page.)
