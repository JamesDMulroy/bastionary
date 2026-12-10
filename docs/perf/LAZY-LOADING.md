# Lazily-Loaded Routes and Components

## Introduction

This doc outlines the best practices for implementing routes and components with lazy loading in an application built using the [Bastionary framework](https://bastionary.com/).

### Route-Level vs Component-Level

When deciding between route-level and component-level lazy loading, consider the following factors:

*   **Complexity**: If a route has many child routes and components, consider loading them at the route level.
*   **Component-internal logic**: If a component has its own internal logic and doesn't rely on other components, consider loading it at the component level.

### Route-Level Lazy Loading

Route-level lazy loading is used when a route has multiple child routes and components.

### Component-Level Lazy Loading

Component-level lazy loading is used when a single component has complex internal logic and doesn't rely on other components.

### Prefetch Hints

To optimize the loading process, you can add prefetch hints to the routes or components.

### Suspense Boundaries

To handle errors that occur during the loading process, create suspense boundaries around the components or routes.

### Error Fallbacks

To provide a fallback for errors that occur during the loading process, add an error fallback to the component or route.

### Example

```yml
// Route-Level Lazy Loading
const routes = [
  {
    path: '/path',
    lazy: true,
    prefetch: true,
    component: () => import('./path'),
  },
];

// Component-Level Lazy Loading
const Component = () => {
  // Complex internal logic here
  // ...
  return (
    <div>
      <!-- Component content here -->
    </div>
  );
};

### API Docs

#### Route-Level Lazy Loading

*   **`lazy`: boolean
    *   Default value: `false`
    *   Description: Enables or disables route-level lazy loading.
*   `prefetch`: boolean
    *   Default value: `false`
    *   Description: Enables or disables prefetching for the route.
*   `component`: function or string
    *   Description: The component or function to be loaded on demand.

#### Component-Level Lazy Loading

*   `lazy`: boolean
    *   Default value: `false`
    *   Description: Enables or disables component-level lazy loading.

### Changelog

*   `2023-02-20`: Initial version.
