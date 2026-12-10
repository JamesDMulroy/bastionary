# ERROR-BOUNDARY
### React Error Boundary Placement, Fallback UI, Error Reporting

A React error boundary is a specific React component that catches and contains errors, 
and the code is re-rendered and re-run to avoid the entire tree crashing.
 
The error boundary should wrap around the components that are likely to throw an error.
 
### Fallback UI
When an error occurs, the fallback UI will be rendered in place of the original UI.
 
Here is an example of how to implement a basic error boundary with a fallback UI:
```jsx
import React, { Component } from 'react';

class ErrorBoundary extends React.PureComponent {
  static getDerivedStateFromError(error) {
    // Log the error for debugging purposes
    console.error(error);
    return { hasError: true };
  }

  componentDidCatch(error) {
    // Render the fallback UI
    return <div>Error: {error.message}</div>;
  }
}

### Error Reporting

To report the error, we can use the `getDerivedStateFromError` method.
```jsx
class ErrorBoundary extends React.PureComponent {
  static getDerivedStateFromError(error) {
    // Report the error to the server
    fetch('/report-error', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ error }),
    })
      .then((response) => response.json())
      .then((data) => console.log('Error reported:', data))
      .catch((err) => console.error('Error reporting failed:', err));
  }
}

### Example Use Case

Here is an example of how to use an error boundary in a simple React component:
```jsx
import React, { Component } from 'react';
import ErrorBoundary from './ErrorBoundary';

class MyComponent extends Component {
  constructor(props) {
    super(props);
    this.state = { x: 0 };
  }

  componentDidMount() {
    // Intentionally cause an error
    this.setState({ x: 'foo' });
  }

  render() {
    if (this.state.x === 'foo') {
      // Render the fallback UI
      return (
        <div>
          <p>Fallback UI</p>
        </div>
      );
    } else {
      // Render the original UI
      return <p>Original UI</p>;
    }
  }
}

In this example, the `ErrorBoundary` component catches the error and renders the fallback UI.
```html
<ErrorBoundary>
  <MyComponent />
</ErrorBoundary>
Note that the `ErrorBoundary` component should be placed around the component that is likely to throw an error.
```html
<ErrorBoundary>
  <MyComponent />
</ErrorBoundary>
