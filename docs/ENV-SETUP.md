# ENV-SETUP.md

## Environment Variables

The following environment variables are required and available for configuration.

### Required Variables

| Name | Description | Default |
| --- | --- | --- |
| `NODE_ENV` | Node.js environment | production |
| `PORT` | Port number | 3000 |
| `DB_HOST` | Hostname or IP address of database host | localhost |
| `DB_USER` | Database username | root |
| `DB_PASS` | Database password | password |
| `DB_NAME` | Database name | bastion |

### Optional Variables

| Name | Description | Default |
| --- | --- | --- |
| `APP_NAME` | Application name | Bastion |
| `SECRET_KEY` | Secret key for secret store | random generated at boot |

### Secret Store

| Name | Description |
| --- | --- |
| `SECURITY_KEY` | Secret key for secret store |

### .env.example

An example `.env` file to get you started.

```bash
NODE_ENV=development
PORT=3001
DB_HOST=localhost
DB_USER=root
DB_PASS=secret
DB_NAME=bastion
APP_NAME=Bastion
SECRET_KEY=your-secret-key

### Validation at Boot

The following validation rules are applied at boot time:

*   Check if `NODE_ENV` is set to `production` or `development`.
*   Check if `PORT` is an integer between 0 and 65535.
*   Check if `DB_HOST` is a non-empty string.
*   Check if `DB_USER` and `DB_PASS` are non-empty strings.
*   Check if `DB_NAME` is a non-empty string.
*   Check if `APP_NAME` is a non-empty string.
*   Check if `SECRET_KEY` is a non-empty string.

Note: The validation rules are subject to change without notice. Always make sure to check the latest documentation.
