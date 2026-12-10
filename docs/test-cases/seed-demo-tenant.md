## Inputs
* **tenant**: 
    * `{"id": "tenant1", "name": "John Doe", "role": "owner"}`

## Expected output
* `Tenant name: John Doe`

## Edge cases
* **Empty tenant**: 
    * `{"id": "", "name": "", "role": ""}`
* **No role**: 
    * `{"id": "tenant2", "name": "Jane Doe", "role": ""}`
* **Role not a string**: 
    * `{"id": "tenant3", "name": "Jane Doe", "role": 123}`

## Errors
* **Missing tenant**
