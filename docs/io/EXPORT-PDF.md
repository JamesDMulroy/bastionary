# EXPORT-PDF.md
### Engine Choice
#### Chromium-PDF
- Pros:
	+ Fast rendering and conversion of HTML to PDF.
	+ Supports many features out of the box.
- Cons:
	+ Not open-source, proprietary and commercial license.
	+ Limited support for JavaScript.
#### wkhtmltopdf
- Pros:
	+ Fast and reliable, open-source and free.
	+ Supports many file formats.
- Cons:
	+ Can be slow for large documents.
#### Puppeteer
- Pros:
	+ Headless Chrome browser, great for headless testing.
	+ Easy to use and configure.
- Cons:
	+ Requires a Chromium browser installation.
	+ Can be slow for large documents.
### Styling
#### CSS Styles
- Use the `--header-spacing` option to adjust header spacing.
- Use the `--footer-spacing` option to adjust footer spacing.
- Use the `--page-breaks` option to adjust page breaks.
#### Accessibility Tags
- `--accessibility` option to enable accessibility features.
- `--accessibility-style` option to style accessibility features.
### Additional Notes
- Use the `--print-media-type` option to specify print media type.
- Use the `--print-orientation` option to specify print orientation.
