# Incident 1: Sev-2 in Bastionary

**Incident Summary**

On 2023-02-20, at 14:00 UTC, Bastionary experienced a Sev-2 incident in which the product's search functionality failed to return results for a subset of users. The incident lasted for approximately 2 hours and 15 minutes, affecting around 1,500 users.

**Timeline**

| Time | Event |
| --- | --- |
| 14:00 UTC | Search functionality failure reported by user A |
| 14:05 UTC | Internal monitoring alerted support team |
| 14:10 UTC | Support team acknowledged incident and initiated investigation |
| 14:15 UTC | Root cause analysis begins |
| 15:00 UTC | Investigation team identifies probable root cause: database replication lag |
| 16:00 UTC | Action item 1: Database performance team is notified to investigate database replication |
| 16:30 UTC | Support team deploys temporary fix to mitigate database replication lag |
| 17:15 UTC | Search functionality returns to normal operation |
| 18:00 UTC | Incident is closed |

**Root Cause Analysis**

The probable root cause of the incident was a database replication lag, which prevented the search functionality from returning results in a timely manner. The replication lag was caused by a combination of factors, including:

* Inadequate database indexing
* Insufficient database resource allocation
* Lack of monitoring and alerting for database performance

**Action Items**

1. **Database Performance Team**

   * Review and optimize database indexing to prevent future replication lag
   * Increase database resource allocation to ensure adequate performance under load
   * Implement monitoring and alerting for database performance to prevent similar incidents

2. **Support Team**

   * Review and update incident response process to include more detailed investigation and analysis
   * Develop and maintain a knowledge base of known causes and fixes for common issues

3. **Development Team**

   * Collaborate with database performance team to ensure search functionality is optimized for future changes to database performance

**Conclusion**

The Sev-2 incident in Bastionary was caused by a combination of inadequate database performance and insufficient monitoring. The support team quickly identified and deployed a temporary fix to mitigate the issue, and the incident was resolved within 2 hours and 15 minutes. The root cause analysis has led to a list of action items to prevent similar incidents and improve overall system performance.
