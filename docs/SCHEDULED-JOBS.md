# SCHEDULED-JOBS

A cron-like scheduler with retries on failure, max concurrency per job, and alerting.
## Overview

A simple and flexible job scheduler for running tasks on a regular schedule.

## Features

### Configuration

* `cron-like` scheduling syntax (`* * * * * *`)
* Automatic retries on failure for up to 3 attempts
* Max concurrency limit per job to prevent overload
* Customizable alerting via email, Slack, or other supported channels

### Usage

1. Create a `jobs` directory with a `job.json` file for each job
2. Format the `job.json` file with the following structure:
```json
{
  "name": "Job Name",
  "schedule": "* * * * *",  # cron-like schedule
  "retry": 3,  # max retries on failure
  "maxConcurrency": 5,  # max concurrent jobs per schedule
  "alert": {
    "channel": "email",
    "to": ["user@example.com"],
    "message": "Job failed to run"
  }
}
3. Run `scheduled-jobs` with the `--schedule` flag and the `jobs` directory as an argument
scheduled-jobs --schedule /path/to/jobs
4. The scheduler will automatically detect and run jobs in the `jobs` directory

### Example

Suppose we have the following `jobs` directory:
```json
{
  "name": "example-job-1",
  "schedule": "0 0 * * *",
  "retry": 3,
  "maxConcurrency": 2,
  "alert": {
    "channel": "email",
    "to": ["user@example.com"],
    "message": "Job failed to run"
  }
}
Running `scheduled-jobs` with the `--schedule` flag and the `jobs` directory as an argument:
scheduled-jobs --schedule /path/to/jobs
The scheduler will run the job every day at 12:00 AM, with a max concurrency limit of 2 and automatic retries on failure. If the job fails 3 times, it will send an email alert to `user@example.com` with the message "Job failed to run".

### API

The `scheduled-jobs` command-line tool exposes a simple HTTP API for managing jobs and schedules. Use the following endpoints to interact with the scheduler:

* `GET /jobs`: Get a list of all jobs
* `POST /jobs`: Create a new job
* `GET /jobs/{jobName}`: Get a specific job by name
* `PUT /jobs/{jobName}`: Update a specific job
* `DELETE /jobs/{jobName}`: Delete a specific job

### API Endpoints

#### GET /jobs

* `GET /jobs` returns a list of all jobs in JSON format:
[
  {
    "name": "Job Name",
    "schedule": "* * * * *",
    "retry": 3,
    "maxConcurrency": 5,
    "alert": {
      "channel": "email",
      "to": ["user@example.com"],
      "message": "Job failed to run"
    }
  },
  {
    "name": "Job Name",
    "schedule": "* * * * *",
    "retry": 3,
    "maxConcurrency": 5,
    "alert": {
      "channel": "slack",
      "to": ["user@example.com"],
      "message": "Job failed to run"
    }
  }
]
#### POST /jobs

* `POST /jobs` creates a new job with the given JSON data:
{
  "name": "New Job Name",
  "schedule": "* * * * *",
  "retry": 3,
  "maxConcurrency": 5,
  "alert": {
    "channel": "email",
    "to": ["user@example.com"],
    "message": "Job failed to run"
  }
}
#### GET /jobs/{jobName}

* `GET /jobs/{jobName}` returns a specific job by name in JSON format:
{
  "name": "Job Name",
  "schedule": "* * * * *",
  "retry": 3,
  "maxConcurrency": 5,
  "alert": {
    "channel": "email",
    "to": ["user@example.com"],
    "message": "Job failed to run"
  }
}
#### PUT /jobs/{jobName}

* `PUT /jobs/{jobName}` updates a specific job with the given JSON data:
{
  "name": "Job Name",
  "schedule": "* * * * *",
  "retry": 3,
  "maxConcurrency": 5,
  "alert": {
    "channel": "email",
    "to": ["user@example.com"],
    "message": "Job failed to run"
  }
}
#### DELETE /jobs/{jobName}

* `DELETE /jobs/{jobName}` deletes a specific job

## Example Use Cases

* Schedule a job to run daily at 12:00 AM
```json
{
  "name": "daily-job",
  "schedule": "0 0 * * *",
  "retry": 3,
  "maxConcurrency": 2,
  "alert": {
    "channel": "email",
    "to": ["user@example.com"],
    "message": "Job failed to run"
  }
}
* Schedule a job to run at 12:00 PM every Monday, Wednesday, and Friday
```json
{
  "name": "twice-a-week-job",
  "schedule": "0 12 * * *",  # 12:00 PM
  "retry": 3,
  "maxConcurrency": 3,
  "alert": {
    "channel": "email",
    "to": ["user@example.com"],
    "message": "Job failed to run"
  }
}
* Schedule a job to run every 30 minutes with a max concurrency limit of 5
```json
{
  "name": "every-30-minutes-job",
  "schedule": "0,30 * * * *",
  "retry": 3,
  "maxConcurrency": 5,
  "alert": {
    "channel": "email",
    "to": ["user@example.com"],
    "message": "Job failed to run"
  }
}
These examples demonstrate how the scheduler can be used to schedule jobs with different frequencies and concurrency limits.
