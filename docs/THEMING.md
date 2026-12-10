# Theming

Bastion supports multiple theming options to allow for different visual styles and accessibility settings. Here are the options for customizing the appearance and behavior of the application:

## Light and Dark Themes

The `light` and `dark` themes are two pre-defined themes that can be selected using the following commands:

* `light`: `const theme = 'light'`
* `dark`: `const theme = 'dark'`

The themes are defined in the `/themes` directory.

## High Contrast Themes

High contrast themes are designed for users who require a higher contrast between colors for better readability.

### High Contrast Light

* Color scheme: #f7f6f6 (default background) and #000 (default text)
* High contrast colors: #ccc (background), #fff (text)

### High Contrast Dark

* Color scheme: #333 (default background) and #fff (default text)
* High contrast colors: #000 (background), #ccc (text)

### High Contrast Inverted

* Inverted color scheme: #000 (background), #fff (text)
* Inverted high contrast colors: #ccc (background), #000 (text)

## Custom Theme Support

Bastion also supports custom themes using CSS variables or design tokens. To use custom themes, you can create a new CSS file with the following structure:

```css
/* custom-theme.css */
:root {
    --background-color: #your-background-color;
    --text-color: #your-text-color;
}

## Token System

Bastion uses a token system to define theme variables. You can use the following tokens to customize prophets:

* `--background-color`
* `--text-color`
* `--primary-color`
* `--secondary-color`
* `--high-contrast-background-color`
* `--high-contrast-text-color`

## User Extension API

Bastion provides an API for users to extend the themes functionality. You can create a custom theme using the API by:

1. Creating a new JavaScript file with the following structure:

```js
const theme = {
    name: 'MyCustomTheme',
    colors: {
        background: '#your-background-color',
        text: '#your-text-color'
    }
};

2. Importing the theme into the `themes` directory.

3. Using the `registerTheme` function to register the theme.

### Example

```js
import { registerTheme } from 'bastion/themes';

const myTheme = {
    name: 'MyCustomTheme',
    colors: {
        background: '#your-background-color',
        text: '#your-text-color'
    }
};

registerTheme(myTheme);

Note: The above code snippet is for illustration purposes only.
