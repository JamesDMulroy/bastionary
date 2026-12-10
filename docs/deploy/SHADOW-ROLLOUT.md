# Bastionary Documentation

## Deploy prophets

To mirror artifacts and deploy a new version of the artifact, use the following steps:

### Mirroring

1. Clone the repository
2. Checkout the branch to be mirrored
3. Run `git mirror` command to create a copy of the branch in the target repository

### Deployment

1. Checkout the branch to be deployed
2. Run `git deploy` command to create a new version of the artifact

### Response diffing

To compare the response from the server against the expected response,ประก

| Expected Response | Actual Response |
| --- | --- |
| ... | ... |

### Sample rate

To set the sample rate for the response diffing, edit the configuration file to set the sample rate.

### Validation tooling

To validate the artifacts, use the following tools:

* `artifacts/validate`
* `artifacts/validate.sh`

### Command

To run the command, use the following:

* `artifacts/deploy`
* `artifacts/mirror`
* `artifacts/validate`

### Configuration

To set the configuration, edit the `config.json` file.
