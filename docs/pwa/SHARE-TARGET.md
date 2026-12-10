# SHARE-TARGET

## Overview

Share Target API is a feature of the Bastionary web service that allows users to share content with others.

## API Endpoints

### `POST /share`

#### Description

Shares a content item (e.g. file, document, image, etc.) with others.

#### Accepts

* `Content-Type`: `application/octet-stream`, `image/jpeg`, `image/png`, `application/pdf`, etc.
* `Accept`: `application/json`
* `Cache-Control`: `no-cache`

#### Query Parameters

* `target` (Required): The ID of the target to share with
* `type`: The type of the content being shared (e.g. `file`, `image`, `link`, etc.)
* `message` (Optional): A message to send with the content
* `title` (Optional): A title for the shared content

#### Request Body

```json
{
  "content": "file",
  "type": "image/jpeg",
  "target": "TARGET_ID",
  "message": "Check it out!",
  "title": "My awesome image"
}

#### Response

```json
{
  "id": "SHARE_ID",
  "target": "TARGET_ID",
  "type": "image/jpeg",
  "content": "https://example.com/image.jpg",
  "message": "Check it out!",
  "title": "My awesome image"
}

## Examples

```bash
curl -X POST \
  'https://example.com/api/docs/pwa/SHARE-TARGET' \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json' \
  -d '{
  "content": "file",
  "type": "image/jpeg",
  "target": "TARGET_ID",
  "message": "Check it out!",
  "title": "My awesome image"
}'
