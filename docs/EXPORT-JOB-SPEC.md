# Bastionary Async Job Spec

## Overview

The Bastionary async job spec is a YAML/JSON file that defines the job execution and configuration settings for a task or workflow. 

### Format

The job spec is in the format of a single YAML or JSON file.

### Formats

Bastionary supports multiple formats for the job spec:

- **CSV**: Comma-separated values file format.
- **JSON**: JavaScript Object Notation file format.
- **Parquet**: Columnar storage file format.

### Expiring Presigned URL

To get a presigned URL for a job, make a POST request to the following endpoint:
POST /v1/signedurls/jobs/{job_id}
Where `{job_id}` is the ID of the job that you want to get a presigned URL for.
