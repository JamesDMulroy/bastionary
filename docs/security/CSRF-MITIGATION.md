**Security Measures Against Cross-Site Request Forgery (CSRF) in Bastionary**

**Overview**

Bastionary has implemented several security measures to protect against Cross-Site Request Forgery (CSRF) attacks, including the use of SameSite cookies, double-submit tokens, and origin checks. These measures are essential to prevent attackers from sending requests to Bastionary on behalf of a user who has already logged in.

### SameSite Cookies

*   **Explanation**: SameSite cookies are used to prevent browsers from sending cross-site requests when a user navigates between sites. When a user logs in, Bastionary sets a SameSite cookie with a specific value to mark that request as legitimate.
*   **Implementation**:

    When a user requests a resource from Bastionary, the server will always verify the presence of this cookie. If the cookie is not present or is not valid, the request will be blocked.
*   **Impact on user experience**: SameSite cookies do not impact user experience in any way.

### Double-Submit Tokens

*   **Explanation**: Double-submit tokens are a token that the user provides in every request to ensure that the request is originating from the same user.
*   **Implementation**:

    When a user logs in, Bastionary generates a double-submit token that must be present in every subsequent request. The token is stored on the client-side and must be included in every request.
*   **Impact on user experience**: Double-submit tokens do not impact user experience in any way.

### Origin Check

*   **Explanation**: Origin check is a mechanism to ensure that the request is originating from the same origin (website).
*   **Implementation**:

    When a user logs in, Bastionary records the origin (website) of the request. Subsequent requests will be checked against this recorded origin to ensure it is the same.
*   **Impact on user experience**: Origin check does not impact user experience in any way.

### Per-Route Exemption Matrix

| Route | SameSite Cookie | Double-Submit Token | Origin Check |
| --- | --- | --- | --- |
| /login | required | required | required |
| /logout | not required | not required | required |
| /csrf/validate | not required | not required | not required |

In this matrix, each route is listed, and for each route, it is specified if SameSite cookie, double-submit token, or origin check is required or not.

### Example Use Case

When a user logs in to the /login route, they will be prompted for their credentials. After logging in, the server will set a SameSite cookie and generate a double-submit token. The user can then navigate to other routes that require SameSite cookies and double-submit tokens, such as /api/user. If the user attempts to access a route that does not require these security measures, such as /public/index.html, the request will not be blocked.

This implementation prevents attackers from sending requests to Bastionary on behalf of a user who has already logged in, effectively protecting against CSRF attacks.
