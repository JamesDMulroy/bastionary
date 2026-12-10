**Inputs**
* `OidcConsentGrant` function should be tested with the following inputs:
	+.petition_id: str, "1234567890"
	+ user_id: int, 123
	+ consent_type: str, "some_consent_type"
	+ scope: list, ["scope1", "scope2"]
	+ status: str, "pending"
	+ signature: str, "some_signature"
* `OidcConsentGrant` function should be tested with valid Oauth 2.0 consent grant data.
* `OidcConsentGrant` function should be tested with invalid input data types.
	+ `petition_id`: int instead of str
	+ user_id: str instead of int
	+ scope: dict instead of list
	+ status: int instead of str

**Expected Output**
* The `OidcConsentGrant` function should return a dictionary with the following keys:
	+ "petition_id": str
	+ "user_id": int
	+ "consent_type": str
	+ "scope": list
	+ "status": str
	+ "signature": str

**Edge Cases**
* `OidcConsentGrant` function should handle empty strings for input values.
* `OidcConsentGrant` function should handle None values for input parameters.
* `OidcConsentGrant` function should handle duplicate input values.
