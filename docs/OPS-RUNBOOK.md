# Common Operational Tasks

## Restart Service
### Restart a service from a failed state

*   `docker-compose restart <service_name>`
*   `docker service restart <service_name>`

## Rotate Keys
### Rotate service keys (e.g. database keys, encryption keys)

*   `docker secret rotate <secret_name> --service <service_name>`
*   `docker service rotate <secret_name>`

## Drain a Node
### Move all tasks from a node to a leader node (for upgrades, maintenance)

*   `docker service drain <node_name>`
*   `docker-compose drain <node_name>`

## Restore from Backup
### Restore a service from a backup

*   `docker service restore <service_name> <backup_name>`
*   `docker-compose restore <service_name> <backup_name>`

## Run Migration
### Run a migration on a service

*   `docker service migrate <service_name> <migration_name>`
*   `docker-compose migrate <service_name> <migration_name>`
