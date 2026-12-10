Here is the requested artifact:

[Shortcuts Manifest](docs/pwa/SHORTCUTS.md)
==============================

### Shortcuts Manifest

#### Overview

This file describes the shortcuts for the app Bastionary.

#### Shortcuts

| Shortcut | Feature | Deep-link |
| --- | --- | --- |
| `home` | Home Page | `/` |
| `about` | About Page | `/about` |
| `settings` | Settings Page | `/settings` |

#### Dynamic Update

To update this manifest, you can add new shortcuts and their corresponding deep-links to the JSON object at the end of the file. For example:
```json
{
  "shortcuts": [
    {
      "name": "help",
      "feature": "Help Page",
      "deep-link": "/help"
    }
  ]
}
This will add a new shortcut for the Help Page with the deep-link `/help`.
