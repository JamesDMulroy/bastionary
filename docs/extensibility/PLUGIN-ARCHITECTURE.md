# Plugin Architecture

## Plugin Host

The plugin host is the central component of the Bastionary system, responsible for managing plugin interactions and providing a standardized interface for plugins to operate within.

## Plugin Sandboxing

Bastionary uses sandboxing to isolate plugins from each other and the host, ensuring that plugins cannot interfere with each other's operations or compromise the system's security.

## Plugin Manifest

Each plugin must declare its dependencies and versioning requirements in a plugin manifest file.

## Plugin Lifecycle

The plugin lifecycle defines the sequence of events that a plugin goes through from loading to termination.

### Load

1.  The plugin is loaded from a file on disk or a remote repository.
2.  The plugin's manifest is parsed and dependencies are resolved.
3.  The plugin is initialized, and any necessary setup or configuration is executed.
4.  The plugin's entry point (entry function) is called.

### Run

1.  The plugin is now active and ready to operate.
2.  The plugin's main execution loop is entered.

### Terminate

1.  The plugin is notified to terminate, and all resources are released.
2.  The plugin's resources are cleaned up, and it is unloaded from memory.

## Kill-Switch

Bastionary provides a kill-switch for terminating plugins, which can be used to quickly shut down a misbehaving or non-responsive plugin.
