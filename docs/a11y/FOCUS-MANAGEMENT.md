# Focus management

A modal must have an accessible name and visible initial focus. Open
a synthetic dialog from a labeled button; use that button as the return
focus target. Inside the modal, focus a sensible first action or a
heading made programmatically focusable for long introductory content.
The background should be inert while the modal is open.

1. Open with the keyboard. Confirm focus is visible inside the dialog.
2. Use Tab and Shift+Tab. Verify sequential focus stays in the open modal.
3. Close with Escape and with the visible close control in separate runs.
4. Restore focus to the trigger, or to a logical next location if it no
   longer exists. Verify background keyboard access resumes.

Provide a real skip link to the main content on repetitive pages. Test
that using it moves the keyboard starting point to that region.
These are fixture steps, not a claim of deployed acceptance.
