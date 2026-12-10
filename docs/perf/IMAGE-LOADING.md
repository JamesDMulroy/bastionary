# IMAGE-LOADING.md

## Table of Contents
  - [Lazy Loading](#lazy-loading)
  - [Eager Loading](#eager-loading)
  - [Srcset and Responsive Images](#srcset-and-responsive-images)
  - [LQIP](#lqip)
  - [Perf](#perf)
  - [Modern formats](#modern-formats)

## Lazy Loading
The goal of lazy loading is to load the image only once the user scrolls down to that point in the page, reducing the initial payload and improving initial page load time.

## Eager Loading
In eager loading, the images are loaded as soon as possible, as soon as the page loads. This approach can have a negative impact on initial page load time, but it can improve user experience by displaying images faster.

## Srcset and Responsive Images
Srcset and Responsive images are used to load the image in different resolutions based on screen size. Srcset is used to specify multiple image sizes and the browser will choose the correct one based on screen size.

## LQIP
LQIP is used to load placeholder images until the real image loads. This can improve user experience by displaying something instead of a blank page.

## Perf
Perf is used to specify the performance of the image loading. It can be set to lazy or eager loading.

## Modern formats
Modern formats like AVIF, WebP, and JPEG-XL are used to improve image compression and performance. They are more efficient and can reduce image size.

### Example
```html
<img srcset="image.jpg" src="image.jpg" lazy loading="true">

### AVIF, WebP, and JPEG-XL
```html
<img srcset="image.avif" src="image.webp" type="image/avif" alt="image">
<img srcset="image.webp" src="image.jpg" type="image/webp" alt="image">
<img srcset="image.jxl" src="image.jpg" type="image/jxl" alt="image">
