# GEO REDIRECT

## Overview

Geo Redirect is a service that allows users to automatically redirect to a specific region or subregion based on the user's IP address.

## How it works

1. The user visits a URL that is protected by Geo Redirect.
2. The service checks the user's IP address to determine their geographic location.
3. Based on their location, the service redirects the user to a specific region or subregion.

## Configuration

### Regions

* Regions are defined in a JSON file (`regions.json`) that contains a mapping of IP ranges to regions.

### Subregions

* Subregions are defined within each region in the same JSON file (`regions.json`) that contains a mapping of IP ranges to subregions.

### Fallback

* If the user's IP address does not match any region or subregion, the service will fallback to a default URL.

### Session Cookies

* The service uses sticky sessions to track user locations.

### Example

* Example `regions.json` file:
```json
{
  "us": {
    "us-west": {
      "192.0.0.0/24"
    }
  },
  "uk": {
    "uk-north": {
      "10.0.0.0/24"
    }
  }
}
* Example URL: `https://example.com/app/us-west`

## Code

* The code for the service is located in `src/main/java/com/example/geo/GeoRedirect.java`.
* The service uses Spring Boot to handle HTTP requests and redirects.
* The service uses the `ip2region` library to determine the user's geographic location.
* The service uses sticky sessions to track the user's location.
* The service has a fallback mechanism to redirect to a default URL if the user's IP address does not match any region or subregion.
