# Helix Editor Config

## Overview

This is the configuration file for the Helix editor, a powerful text editor designed for development and coding tasks.

## Sections

### [Global Settings](#global-settings)

* `theme`: The theme to use for the editor. Currently set to `dark`.
* `font`: The font to use for the editor, set to `Fira Code`.
* `fontSize`: The font size to use for the editor, set to `14`.

### [LSP (Language Server Protocol) Settings](#lsp-settings)

* `lspEnabled`: Enable or disable the Language Server Protocol (LSP) feature, set to `true`.
* `lspHost`: The host for the LSP, set to `http://localhost:8080`.
* `lspPort`: The port for the LSP, set to `8080`.
* `lspRoot`: The root directory for the LSP, set to `/`.

### [Theme Settings](#theme-settings)

* `themeName`: The name of the theme to use, set to `myTheme`.

### [Syntax Settings](#syntax-settings)

* `syntaxHighlighting`: Enable or disable syntax highlighting, set to `true`.
* `indentation`: Set the indentation settings, set to `4`.

## Example

This is an example of how to configure the Helix editor:

# Global Settings
theme = 'dark'
font = 'Fira Code'
fontSize = 14

# LSP Settings
lspEnabled = true
lspHost = 'http://localhost:8080'
lspPort = 8080
lspRoot = '/'

# Theme Settings
themeName = 'myTheme'

# Syntax Settings
syntaxHighlighting = true
indentation = 4
