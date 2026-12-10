# Inputs

* `request`: dictionary
	+ `{"type": "start", "id": 1, "data": "initial data"}`
	+ `{"type": "action", "id": 1, "data": "some data"}`
* `call_next`: function
	+ A function that takes an object and returns an object

# Expected output

* `{"type": "result", "id": 1, "data": "processed data"}`

# Edge cases

* `request` is `None`
	+ Expected output: `None`
* `call_next` is `None`
	+ Expected output: `None`
* `request` is not a dictionary
	+ Expected output: `ValueError`
* `call_next` is not a function
	+ Expected output: `TypeError`

# Errors

* `request` has invalid keys
	+ Expected output: `ValueError`
* `call_next` has invalid arguments
	+ Expected output: `TypeError`
