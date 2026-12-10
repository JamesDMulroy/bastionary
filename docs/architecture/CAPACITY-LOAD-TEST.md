# CAPACITY-LOAD-TEST

## Overview

This test measures the maximum capacity of the system by simulating multiple user requests and observing the response time.

### Profile

| User | 100 concurrent users |
| --- | --- |
| Load Duration | 5 minutes |

### Pattern

* Ramp up to 100 users over 1 minute
* Keep constant load for 4 minutes
* Ramp down after 5 minutes

### Success Criteria

* All requests should be completed within 1 second
* No error rate higher than 5%
* 99% of requests should be completed within 100ms

### Environment

* Hosts: [list of hosts]
* Database: [database details]
* Network: [network details]
* Other: [other environment details]

### Tool

* [Tool name]: [tool version]

### Run

* Run the test with the following command: [command]
* Run the test on [date] at [time]

### Notes

 prophets: [list of notes]

### Results

| Metric | Value |
| --- | --- |
| Max Users | 100 |
| Average Response Time | 0.5s |
| Error Rate | 2% |
| 99% Response Time | 100ms |

### Conclusion

The system was able to handle 100 concurrent users with an average response time of 0.5s and an error rate of 2%. The system's capacity is 100 users.
