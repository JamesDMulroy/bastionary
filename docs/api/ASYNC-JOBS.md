# Async Job Pattern

The async job pattern is a way to run long-running tasks on a server and provide progress feedback to the client in real-time.

## Overview

The async job pattern consists of two main components:

1. **Job ID**: A unique identifier for the job that will be used to track its progress and status.
2. **Webhook**: A callback URL that the client can use to receive updates on the job's status and progress.

## Steps

1. **Create a job**: The client creates a new job and sends a POST request to the server with the job details.
2. **Server processes the job**: The server processes the job and updates its status and progress in real-time.
3. **Client polls for status**: The client periodically polls the server for the job's status using the job ID.
4. **Server returns status and progress**: The server returns the current status and progress of the job to the client.
5. **Client receives status and progress**: The client receives the status and progress and updates its own state accordingly.

## Advantages

*   Allows for real-time progress feedback to the client.
*   Enables long-running jobs to be executed without blocking the client.
*   Provides a way to track and cancel jobs.

## Disadvantages

*   Adds complexity to the system.
*   Requires additional infrastructure to support the polling mechanism.

## Example Use Cases

*   Image processing
*   Data import or export
*   Complex computations

## Code Snippets

### Server Side

```java
import com.typesafe.config.Config;
import play.libs.JsonConfig;

public class AsyncJob {
  private final JobStatus status;
  private final String jobId;

  public AsyncJob(String jobId) {
    this.status = JobStatus.CREATED;
    this.jobId = jobId;
  }

  public void process() {
    // Process the job logic here
  }

  public void updateStatus(JobStatus status) {
    this.status = status;
  }

  public JobStatus getStatus() {
    return this.status;
  }

  public String getJobId() {
    return this.jobId;
  }
}

```java
import play.libs.JsonConfig;

public class JobService {
  private final Map<String, AsyncJob> jobs = new HashMap<>();

  public void createJob(String jobType, String jobId) {
    AsyncJob job = new AsyncJob(jobId);
    jobs.put(jobId, job);
  }

  public AsyncJob getJob(String jobId) {
    return jobs.get(jobId);
  }

  public void updateJobStatus(String jobId, JobStatus status) {
    AsyncJob job = jobs.get(jobId);
    job.updateStatus(status);
  }
}

### Client Side

```java
import play.libs.JsonConfig;

public class AsyncJobClient {
  private final JobService jobService;

  public AsyncJobClient(JobService jobService) {
    this.jobService = jobService;
  }

  public void runJob(LongRunningJobType jobType) {
    String jobId = UUID.randomUUID().toString();
    jobService.createJob(jobType, jobId);

    // Poll for status and progress
    AsyncJob job = jobService.getJob(jobId);
    while (job.getStatus() == JobStatus.CREATED) {
      Thread.sleep(1000); // Wait for 1s
    }

    // Handle job completion
    if (job.getStatus() == JobStatus.DONE) {
      // Handle job completion logic here
    } else if (job.getStatus() == JobStatus.FAILED) {
      // Handle job failure logic here
    }
  }
}

### Webhook

```java
import play.libs.JsonConfig;

public class WebhookClient {
  public void onProgress(JobProgress progress) {
    // Handle progress updates here
  }

  public void onCompletion(JobCompletion completion) {
    // Handle job completion here
  }

  public void onFailure(JobFailure failure) {
    // Handle job failure here
  }
}

Note: The above code is in Java, but the pattern can be applied to other programming languages as well.
