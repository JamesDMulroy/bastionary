# Paginators

This module contains client SDK helpers for paginating responses from the API.

## Overview

These helpers allow for easy handling of API responses that contain pagination. 

## Paginators

### Paginators

The `Paginators` function is the base class for all paginators, and provides basic functionality for handling pagination.

### Example

```javascript
const paginators = new Paginators(apiClient);
const paginator = new Paginators();

// Paginators function call
const result = paginator.get('GET /users', { params: { limit: 5 } });

// or Paginators async iterator function
async function* fetchPaginators() {
  for await (const item of paginator.asyncIterator('GET /users', { params: { limit: 5 } )) {
    // Process item
  }
}

### Paginators with options

You can also pass options to the Paginators function:

```javascript
const paginators = new Paginators({ 
  maxPages: 100,
  retry: 3, 
  timeout: 10000
});

const result = paginators.get('GET /users', { params: { limit: 5 } });

### Paginators methods

#### `get()`

The `get()` method fetches data from the API.

```javascript
get(path: string, options: { params: Object, headers: Object }): Promise<any>

#### `asyncIterator()` 

The `asyncIterator()` method fetches data from the API and returns an async iterator.

```javascript
asyncIterator(path: string, options: { params: Object, headers: Object }): AsyncIterable<any>

### Paginators events

The Paginators class emits the following events:

```javascript
 Paginators.on('success', (result) => {
  // Process result
});

Paginators.on('error', (error) => {
  // Process error
});

### Paginators error handling

The Paginators class will automatically retry requests in case of errors. You can configure the number of retries by passing the `retry` option to the Paginators function.

```javascript
const paginators = new Paginators({ 
  retry: 3
});

### Paginators timeout

The Paginators class will automatically timeout requests. You can configure the timeout by passing the `timeout` option to the Paginators function.

```javascript
const paginators = new Paginators({ 
  timeout: 10000
});

### Paginators maxPages

The Paginators class will automatically stop fetching pages when it reaches the maximum number of pages. You can configure the maximum number of pages by passing the `maxPages` option to the Paginators function.

```javascript
const paginators = new Paginators({ 
  maxPages: 10
});

### Paginators events example

```javascript
const paginators = new Paginators();

paginators.on('error', (error) => {
  console.error('Error:', error);
});

paginators.on('success', (result) => {
  console.log('Result:', result);
});

paginators.get('GET /users', { params: { limit: 5 } });

### Paginators async iterator example

```javascript
const paginators = new Paginators();

paginators.on('error', (error) => {
  console.error('Error:', error);
});

paginators.on('success', (result) => {
  console.log('Result:', result);
});

async function fetchPaginators() {
  for await (const item of paginators.asyncIterator('GET /users', { params: { limit: 5 } )) {
    console.log('Item:', item);
  }
}
