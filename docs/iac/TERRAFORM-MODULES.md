**Terrafom Modules**
===============

The Terrafom modules are organized into a specific directory structure to facilitate easy maintenance and updates. The modules are versioned to ensure that changes are tracked and can be easily rolled back if needed.

**Directory Structure**
-------------------

The Terrafom modules are organized into the following directories:

* `./modules/` - This directory contains all the Terraform modules.
* `./modules/./${MODULE_NAME}/` - This directory contains the module's configuration.
* `./modules/./${MODULE_NAME}/version` - This file contains the module's version information.

**Module Versioning**
------------------

The module version is managed using a `version` file in the module's directory. The version file contains the following information:

* `module_id` - The unique identifier of the module.
* `module_version` - The version of the module.
* `module_name` - The name of the module.
* `description` - A short description of the module.

**State Backend**
--------------

The state backend is used to store the module's state. The state backend is managed using the `terraform state` command.

**Plan-Apply Gate**
-----------------

The plan-apply gate is used to validate the module's plan before applying it. The plan-apply gate is managed using a set of rules defined in the `plan-apply.rules` file.

**Sensitive Output Rules**
---------------------

The sensitive output rules are used to filter out sensitive information from the module's output. The sensitive output rules are managed using a set of rules defined in the `sensitive-output.rules` file.

**Example**
--------

Here is an example of what the module structure might look like:
modules/
module1/
version
module1.version
module1.id
module1.name
module1.description
state
plan-apply.rules
sensitive-output.rules
