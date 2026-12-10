# HOOK-SYSTEM

The HOOK-SYSTEM is a system for managing pre/post processing hooks in the AppBastionary framework.

## Overview

The HOOK-SYSTEM is designed to provide a standardized way of executing pre/post processing hooks in AppBastionary. It allows for flexible and modular management of hooks, enabling developers to create custom hooks that can be chained together in various ways.

## Key Features

### Pre/Post Hooks

* Pre hooks are executed before the actual action is performed
* Post hooks are executed after the actual action is performed

### Ordering

Hooks can be ordered to determine the execution order of the pre/post hooks. The ordering system is based on the priority of the hook, with higher priority hooks being executed first.

### Chaining

Hooks can be chained together to create complex execution flows. This allows for the creation of custom execution flows that can be reused in different parts of the application.

### Error Isolation

Hooks can be isolated from errors to prevent them from affecting the execution of other hooks. This ensures that errors do not propagate and cause unintended behavior.

## API

The HOOK-SYSTEM provides the following API:

### Hook

* `execute` - Execute the hook
* `setPriority` - Set the priority of the hook
* `setIsolationLevel` - Set the error isolation level of the hook

### HOOK-SYSTEM

* `getHook` - Get a hook by name
* `getHooks` - Get all hooks
* `executeHook` - Execute a hook
* `addHook` - Add a new hook
* `removeHook` - Remove a hook
* `setOrder` - Set the order of a hook
* `chainHooks` - Chain multiple hooks together
* `isolateHook` - Isolate a hook
