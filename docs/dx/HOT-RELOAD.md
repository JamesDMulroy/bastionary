# HOT-RELOAD

## Overview

Hot-reload is a feature in Vue.js that allows for the hot-reloading of components when they change, even without a full page reload.

## Dev Mode

In dev mode, hot-reload is enabled by default. This feature is particularly useful during development, as it allows for rapid iteration and testing.

### Fallback Path

When enabled, the fallback path will be automatically updated when a component's code changes. This allows developers to see the effects of their changes without having to manually refresh the page.

### State Preservation

Hot-reload also preserves the state of the application, including all components and their properties. This makes it easier to test and debug the application, as any changes made to the application's state are preserved between reloads.

## Configuration

To enable hot-reload, simply add the following configuration to your `vue.config.js` file:

```javascript
module.exports = {
  devServer: {
    hot: true
  }
}

This will enable hot-reload for development mode.

### Example Use Case

Here's an example of how hot-reload can be used in practice:

```javascript
// my-component.vue
<template>
  <div>
    <p>{{ message }}</p>
  </div>
</template>

<script>
export default {
  data() {
    return {
      message: 'Hello, world!'
    }
  }
}

```javascript
// main.js
import Vue from 'vue'
import myComponent from './my-component.vue'

const app = new Vue({
  render: (h) => {
    return <div><my-component msg="message" /></div>
  }
})

app.$mount('#app')

In this example, if you modify the `my-component.vue` file, the changes will be automatically reflected in the application, without having to manually refresh the page.
