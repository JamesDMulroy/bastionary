`# Interactive Prompt UX

## Overview

Bastionary's interactive prompt provides a flexible and accessible way to interact with the tool.

## Features

- **Escape Behavior**: Pressing the `Escape` key will close the current interactive prompt and return to the main menu.
- **Accessibility**: The interactive prompt has been designed to be accessible for users with disabilities, including screen readers and high contrast mode.
- **Fallback**: The `--no-prompt` flag can be used to disable interactive prompt and fall back to a basic non-interactive mode.

## UX Design

1. The interactive prompt appears when a user navigates to the root menu or when an action is required.
2. The prompt displays relevant information, such as commands available and their effects, as well as any errors that may have occurred in the past.
3. The user can interact with the prompt by pressing keyboard keys to select options, navigate, or execute actions.

### Interactive Prompt Layout

| Key | Behavior |
| --- | --- |
| Enter | Execute selected action |
| Up/Down Arrow | Move up/down the list of options |
| Tab/Shift+Tab | Move focus between options |
| ESC | Close prompt and return to main menu |

### Example

When the user navigates to the root menu, the interactive prompt appears:

> Bastionary
> Options:
> 1. Create New Project
> 2. Import Existing Project
> 3. Quit

User presses `1` to select the `Create New Project` option. The prompt updates with a new set of options:

> Creating new project...
> Options:
> 1. Set Project Name
> 2. Set Project Description
> 3. Set Project Location
> 4. Finish

User presses `4` to finish creating the new project. The prompt closes and the user is back at the root menu.
