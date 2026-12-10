### Artifact: Bastionary Image CDN

#### Docs URL
https://example.com/docs/bastionary/image-cdn

#### Description
The Bastionary Image CDN is a service that provides transformed images for the app.

#### Image Transformation Params
The following parameters can be used to transform images:

* `format`: The format of the transformed image (e.g. `jpg`, `png`, `gif`, etc.)
* `width` and `height`: The dimensions of the transformed image
* `type`: The type of transformation to apply (e.g. `crop`, `resize`, `crop-resize`, etc.)

#### Format Negotiation
The CDN will automatically detect the format of the requested image and return it in the requested format. However, if you want to request a specific format, you can specify it in the `format` parameter.

#### Responsive Sizing
The CDN will automatically adjust the size of the image based on the device screen size. You can also specify a custom size using the `width` and `height` parameters.

#### Cache Key
The cache key is used to cache the transformed image. It's a unique key that is generated based on the transformation parameters. You can specify a custom cache key using the `cache_key` parameter.

#### Example Use Cases
* Transform an image to a specific format: `https://example.com/transformed-image.jpg?format=jpg&width=300&height=200`
* Crop an image: `https://example.com/transformed-image.jpg?type=crop&x=100&y=100&width=300&height=200`
* Resize an image: `https://example.com/transformed-image.jpg?type=resize&width=300&height=200`
* Get a responsive image: `https://example.com/transformed-image.jpg?width=auto&height=auto`

#### API Documentation
The CDN provides a REST API to interact with it. You can make a GET request to the following endpoint to get a transformed image:

`GET /api/transformed-image.jpg?format=jpg&width=300&height=200`

#### Response Format
The transformed image will be returned in the format specified in the `format` parameter.

#### Caching
The transformed images are cached on the server-side for 30 minutes. If the image has been transformed recently, the cached version will be returned instead of re-transforming it.
