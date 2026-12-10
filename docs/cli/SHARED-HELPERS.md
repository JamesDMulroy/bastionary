# SHARED-HELPERS.md

## Overview
This document outlines the shared helpers used in the application.
### CLI helpers
#### Output helpers
The following functions can be used to output formatted messages to the terminal.

##### `success`
Outputs a success message to the terminal.
```bash
echo 'success "message" "Message to output" | success
| Argument | Description |
| --- | --- |
| `message` | The message to output |
| `color` | The color to output the message in (default: green) |

##### `error`
Outputs an error message to the terminal.
```bash
echo 'error "Message to output" | error
| Argument | Description |
| --- | --- |
| `message` | The message to output |
| `color` | The color to output the message in (default: red) |

##### `info`
Outputs an informational message to the terminal.
```bash
echo 'info "Message to output" | info
| Argument | Description |
| --- | --- |
| `message` | The message to output |
| `color` | The color to output the message in (default: blue) |

##### `warning`
Outputs a warning message to the terminal.
```bash
echo 'warning "Message to output" | warning
| Argument | Description |
| --- | --- |
| `message` | The message to output |
| `color` | The color to output the message in (default: yellow) |

##### `prompt`
Prompts the user with a question.
```bash
echo 'prompt "Prompt to output" | prompt
| Argument | Description |
| --- | --- |
| `prompt` | The prompt to output |
| `default` | The default answer to use if none is provided |

##### `confirm`
Prompts the user to confirm an action.
```bash
echo 'confirm "Prompt to output" | confirm
| Argument | Description |
| --- | --- |
| `prompt` | The prompt to output |
| `default` | The default answer to use if none is provided |
| `yesno` | The message to display when the user confirms |

#### File I/O helpers
The following functions can be used to read and write files.

##### `readFile`
Reads a file and outputs its contents to the terminal.
```bash
echo 'readFile "file.txt" | readFile
| Argument | Description |
| --- | --- |
| `file` | The file to read |

##### `writeFile`
Writes the output to a file.
```bash
echo 'writeFile "file.txt" | writeFile
| Argument | Description |
| --- | --- |
| `file` | The file to write to |

#### Error formatting helpers
The following functions can be used to format error messages.

##### `errorWithCode`
Formats an error message with an error code.
```bash
echo 'errorWithCode "error code" "Message to output" | errorWithCode
| Argument | Description |
| --- | --- |
| `code` | The error code |
| `message` | The message to output |

##### `errorWithDescription`
Formats an error message with a description.
```bash
echo 'errorWithDescription "Description to output" "Message to output" | errorWithDescription
| Argument | Description |
| --- | --- |
| `description` | The description to output |
| `message` | The message to output |
