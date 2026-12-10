# Bastionary

## Advanced Tutorial

This tutorial will cover advanced features and use cases for [Bastionary](https://github.com/getsentry/bastionary).

### Overview

[TOC](#table-of-contents)

Bastionary is a powerful and flexible tool for building, managing and monitoring applications with high quality observability. This tutorial will guide you through more complex use cases and features.

### Custom Extensions

You can write custom extensions to extend the functionality of Bastionary. This can be achieved by creating a new plugin that implements the required interfaces.

### Automation Patterns

Bastionary can be used with automation tools to automate the monitoring and management of your application.

### Power-User Tutorial

This section will cover more advanced use cases and features of Bastionary.

### Example

This is an example of how to use Bastionary with a custom extension.

#### Creating a custom extension

To create a custom extension, you need to create a new plugin that implements the required interfaces.

```python
import json
from bastionary import Extension, Config

class CustomExtension(Extension):
    def __init__(self, config: Config):
        self.config = config

    def get_config(self):
        return self.config.get('custom_extension', {})

    def on_new_event(self, event):
        # Process the event here
        print(f"New event: {event}")

# Register the extension
custom_extension = CustomExtension(config)
bastionary.register_extension(custom_extension)

#### Using automation tools

Bastionary can be used with automation tools to automate the monitoring and management of your application.

```yml
# bastionary.yml
extensions:
  - name: custom_extension
    class: CustomExtension
    config:
      # Configuration for the extension

### Table of Contents

* [Advanced Tutorial](#advanced-tutorial)
    + [Custom Extensions](#custom-extensions)
    + [Automation Patterns](#automation-patterns)
    + [Power-User Tutorial](#power-user-tutorial)
* [Creating a Custom Extension](#creating-a-custom-extension)
* [Using Automation Tools](#using-automation-tools)
