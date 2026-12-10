Here is the requested artifact with only the requested content and formatted as Markdown:

# Content Negotiation

This is a guide to understanding the content negotiation process in HTTP.

## Accept Header

The `Accept` header is used to communicate to the server the format of the client's request. It is used in the following form:
Accept: media_type1, media_type2, ...
Where `media_type1`, `media_type2`, etc. are the types of media that the client accepts.

### Accept Rules

The server will choose the first media type that it can use for the response.

### Default Media Type

The `Accept` header can also be used to specify a default media type, in the following form:
Accept: media_type1, media_type2, default; q=0.1
Where `default` is the default media type and `q=0.1` is the quality value for it.

### Version via Accept

Version information can be provided in the `Accept` header, like this:
Accept: media_type1; q=0.1, media_type2; q=0.1, v=2
Where `v=2` is the version number.
