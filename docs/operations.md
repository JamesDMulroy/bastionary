**Health Checks**
----------------

### Disk Checks

* Check if /data is at 90% or higher
* Check if /var is at 80% or higher

### System Checks

* Check if all services are running: redis, elasticsearch, k8s-apiserver
* Check if all docker containers are running
* Check if kubernetes master API is reachable

### Restart Procedures

* If services are not running, restart them
* If a single service is not running, restart just that service
* If all services are down, restart all services

### Backup

* Run daily at 2am
* Backup data to /backup
* Compress and rotate logs

### On-Call Escalation

* If any health checks fail, notify on-call team
* On-call team must respond within 5 minutes
* If issue cannot be resolved within 30 minutes, call in backup on-call team
* If backup team cannot resolve issue, call site reliability team.
