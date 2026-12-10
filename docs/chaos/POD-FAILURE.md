# POD-FAILURE: Random Pod Scenario

## Success Criteria
* The pod is terminated and restarted successfully
* The pod's replica and rollout history are correctly updated
* No unexpected resource leaks or crashes occur

## Expected Recovery Time

| Scenario | Duration |
| --- | --- |
| Crash | 5 minutes |
| Terminate | 2 minutes |
| Unrecoverable failure | 10 minutes |

## Monitoring Assertions

### Crash

*   `kubectl get pods <POD_NAME> --output-watch` shows pod termination
*   `kubectl get pods <POD_NAME> --output-watch` shows no restart attempts
*   `kubectl logs <POD_NAME>` shows the reason for the crash

### Terminate

*   `kubectl get pods <POD_NAME> --output-watch` shows no termination
*   `kubectl rollout status <POD_NAME>` shows successful rollout
*   `kubectl get pods <POD_NAME> --output-watch` shows the pod is running

### Unrecoverable failure

*   `kubectl get pods <POD_NAME> --output-watch` shows the pod termination
*   `kubectl get pods <POD_NAME> --output-watch` shows a new rollout
*   `kubectl logs <POD_NAME>` shows the reason for the failure
