`# FOCUS-MANAGEMENT
## Summary

This document provides an overview of focus management practices in the context of the app Bastionary. Focus management is crucial to ensure a seamless user experience by preventing the user from getting trapped in a specific part of the app and to provide an intuitive interface to navigate through the app.

## Key Practices
### 1.  Focus Trap
#### Description
The focus trap occurs when the user's focus is stuck on a specific element or group of elements, such as a modal window or an input field, and cannot be moved away from that area until the user takes an action to break it, like pressing the 'tab' key or a specific button. In the case of Bastionary, focus trap is not used intentionally, but due to the nature of some UI components, focus might get stuck on a particular element.

#### Solution
To avoid focus trap in the app, the following solutions should be implemented:
- Avoid using focusable elements like links, buttons, or input fields in the modal windows or other regions that should not get focus.
- Use `role="application" or "dialog"` attribute on the modal window to indicate that it's a dialog box.
- Set `tabindex` attribute on the first focusable element inside the modal window or other region.
- Ensure that the focusable elements inside the modal window or other region do not get focus when the modal is opened.

### 2.  Focus Restore on Close
#### Description
When a modal window is closed, the focus should be restored to the original point where the user was before opening the modal.

#### Solution
To restore focus on close:
- The original focus point should be stored before the modal window is opened.
- The focus point should be restored when the modal window is closed.

### 3.  Programmatic Focus Moves
#### Description
Programmatic focus moves are used to move the focus to a specific element in the app without relying on the user's keyboard navigation.

#### Solution
To implement programmatic focus moves:
- When an element becomes visible, move the focus to that element.
- When an element is removed or goes away, remove the focus from that element.

## Patterns
### 1.  Skip Patterns
#### Description
Skip patterns are used to skip focus from elements that are not relevant or should not receive focus.

#### Solution
To implement skip patterns:
- Avoid using skip patterns for accessibility features like skip to content or skip to header.
- Use `role="presentation"` attribute on non-focusable elements to indicate that they should not be focused.
- Use CSS to skip elements that do not need focus.
