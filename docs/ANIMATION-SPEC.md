# ANIMATION-SPEC
### Animation Spec

This document outlines the animation specs for the project.

### Animation Types

* Fade
* Slide
* Scale
* Morph

### Fade

* Duration: 200ms
* Easing: linear
* Fallback: No fallback

### Slide

* Duration: 300ms
* Easing: ease-in
* Fallback: Scale

### Scale

* Duration: 400ms
* Easing: ease-out
* Fallback: Fade

### Morph

* Duration: 500ms
* Easing: ease-in-out
* Fallback: Slide

### Easing Tokens

* linear
* ease-in
* ease-out
* ease-in-out

### Transition Catalog

* Fade
* Scale
* Morph
* Slide

### Reduced Motion Fallbacks

* For fade and scale animations, use slide as fallback
* For slide and morph animations, use fade as fallback
