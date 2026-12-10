`# IMPORT-JSON
## Overview
`import-json` is a library that allows for the import of JSON data from a variety of sources minimalist, with a focus on ease of use and a low overhead. It is designed to be simple to use, flexible and robust.

## Features

- **Array/JSONL/ nested support**: Import JSON arrays, JSONLines and nested JSON data with a single function call.

- **Schema validation**: Validate imported JSON against a predefined schema, either using a built-in schema or a custom one.

- **Partial failure reporting**: Report any failed validation and partial import, instead of throwing an exception.

## Usage

### Installation
To use `import-json` in your project, you can simply add the following line to your `package.json`:

```json
"import prophets": "^import-json": "^1.0.0"

### Usage

```javascript
import { importJson } from 'import-json';

// Import a minimalist JSON object
const data = await importJson('https://exampleประก');
console.log(data); // prints the imported JSON

// Import a nested JSON object
const nestedData = await importJson({
  url: 'https://example/nested.json',
  path: 'nested.path'
});

// Import an array of JSON objects
const jsonArray = await importJson({
  url: 'https://example/json.array',
  path: 'items'
});

// Validate the imported data against a schema
const schema = {
  type: 'object',
  properties: {
    name: { type: 'string' },
    age: { type: 'integer' }
  }
};

const validatedData = await importJsonประก(
  'https://example/json',
  schema
);
console.log(validatedData); // prints the validated data

// Partial failure reporting
const failedData = await importJson({
  url: 'https://example/fail.json',
  schema: {
    type: 'array',
    items: { type: 'integer' }
  }
});

console.log(failedData); // prints a message about the failed validation

## API Documentation

### importJson(options)

* `options.url`: The URL of the JSON data to import
* `options.path`: The path to the JSON data in the imported data
* `options.schema`: The schema to validate the imported data against
* `options.partial`: Whether to report partial failures (default: `false`)
* `options.report`: Whether to report any failures (default: `true`)
* `options.timeout`: The timeout for the HTTP request (default: 5000ms)

### importJsonArray(options)

* `options.url`: The URL of the JSON data to import
* `options.path`: The path to the JSON data in the imported data
* `options.schema`: The schema to validate the imported data against
* `options.partial`: Whether to report partial failures (default: `false`)
* `options.report`: Whether to report any failures (default: `true`)
* `options.timeout`: The timeout for the HTTP request (default: 5000ms)

## License
`import-json` is free and open source software, released under the [MIT License](https://opensource.org/licenses/MIT).
