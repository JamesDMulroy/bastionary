Here is the Markdown document you requested:

# Docker Quickstart

## Rationale
Docker is a platform for building, shipping, and running applications in containers. The following guide is a quick start guide for setting up a local development environment using Docker.

## Prerequisites
- Docker must be installed on your local machine.
- Familiarity with the terminal and the command line is recommended.

## Getting Started
### Step 1: Create a new Dockerfile
Create a new file named `Dockerfile` in your project directory with the following contents:
```dockerfile
# Use an official base image to avoid a lot of unnecessary dependencies
FROM --platform=linux/amd64 openjdk:11-jdk-alpine as builder

# Set environment variables
ENV JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64

# Copy the source code into the image
COPY . /app

# Run the command to build the jar file
RUN javac --build-classpath /app/dependency/*:*.jar

# Set the working directory to /app
WORKDIR /app

# Expose the port the app will use
EXPOSE 8080

# Run the command to run the app
CMD ["java", "-jar", "/app/your-app.jar"]

### Step 2: Create a Docker Compose file
Create a new file named `docker-compose.yml` in your project directory with the following contents:
```yml
version: '3'

services:
  app:
    build: .
    ports:
      - "8080:8080"
    environment:
      - JAVA_OPTS=-Xmx512
      - JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
    volumes:
      - .:/app

  db:
    image: mysql:8.0
    environment:
      - MYSQL_ROOT_PASSWORD=password
    ports:
      - "3306:3306"

### Step 3: Build and run the application
Navigate to the project directory and run the following command:
```bash
docker-compose up --build

### Step 4: Check the application
Open a web browser and navigate to `http://localhost:8080` to check the application.

### Step 5: Run tests
Run the following command to run the application tests:
```bash
docker-compose run app your-test-command

### Step 6: Clean up
Stop the application:
```bash
docker-compose stop
docker-compose down

### Step 7: Build cache strategy
Docker has a build cache strategy to speed up the build process. However, this can also cause unexpected behavior. The strategy for this project will be to disable the build cache. You can do this by adding the following to your `docker-compose.yml` file:
```yml
build:
  cache: off
  target: your-app.jar

### Step 8: Multi-stage build
This project will use a multi-stage build to optimize the build process. The first stage is for building the jar file, the second stage is for running the application. The following is an example of how the `Dockerfile` file will look like for this project:
```dockerfile
# Stage 1: Build
FROM --platform=linux/amd64 openjdk:11-jdk-alpine as build
...

### Step 9: Multi-stage environment variables
You can set environment variables for the application in the second stage. The following is an example of how you can set environment variables:
```dockerfile
# Stage 1: Build
FROM --platform=linux/amd64 openjdk:11-jdk-alpine as build
...

# Stage 2: Run
FROM --platform=linux/amd64 openjdk:11-jdk-alpine
ENV JAVA_OPTS=-Xmx512
ENV JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64

### Step 10: Multi-stage volumes
You can mount volumes from the host machine to the container in the second stage. The following is an example of how you can mount volumes:
```dockerfile
# Stage 1: Build
FROM --platform=linux/amd64 openjdk:11-jdk-alpine as build
...

# Stage 2: Run
FROM --platform=linux/amd64 openjdk:11-jdk-alpine
VOLUME .:/app
