# FUNCTION-BUDGET.md

* **cpu-budget**: 10%
* **mem-budget**: 100MB
* **timeout-budget**: 300s
* **monitoring-interval**: 1m
* **regression-alerts**: true

* `app`: 
  * `cpu-budget`: 50%
  * `mem-budget`: 100MB
  * `timeout-budget`: 300s
  * `monitoring-interval`: 1m
  * `regression-alerts`: true

* `api`: 
  * `cpu-budget`: 20%
  * `mem-budget`: 50MB
  * `timeout-budget`: 100s
  * `monitoring-interval`: 1m
  * `regression-alerts`: false

* `worker`: 
  * `cpu-budget`: 40%
  * `mem-budget`: 200MB
  * `timeout-budget`: 200s
  * `monitoring-interval`: 2m
  * `regression-alerts`: true
