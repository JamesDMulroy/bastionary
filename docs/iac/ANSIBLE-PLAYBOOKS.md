# ANSIBLE Playbooks for Non-Immutables Hosts
===========================

Ansible Playbooks for non-immutable hosts are playbooks that are designed to be executed on hosts that do not have an immutable filesystem.

## Overview

These playbooks are meant to be run on hosts that are managed by an organization and require more flexibility in their configuration management.

## Playbooks

### Non-Immutables Playbooks

These playbooks are designed to be run on non-immutable hosts.

* `ประก_non_immutable.yml`: This playbook is used to install and configure a non-immutable host.
* `config_non_immutable.yml`: This playbook is used to configure the non-immutable host.

### Playbook Structure

Each playbook is structured as follows:

* `hosts`: The hosts that the playbook will be executed on.
* `vars`: The variables that are used in the playbook.
* `tasks`: The tasks that are executed in the order they are defined.

### Example Playbook

Here is an example of a non-immutable playbook:
```yaml
---
- name: Install and configure non-immutable host
  hosts:
    - host1
    - host2
  vars:
    package_name: my_package
    version: 1.0.0
  tasks:
    - name: Install package
      apt:
        name: "{{ package_name }}"
        state: present
        version: "{{ version }}"
This playbook installs a package on the specified hosts with the given version.

Note: This is a basic example and you should customize it according to your needs.

### Variables

Variables are used to store values that are used throughout the playbook. You can define variables in the `vars` section of the playbook.

### Tasks

Tasks are the actions that are executed in the order they are defined. You can use the `tasks` section of the playbook to define tasks.

### Examples

Here are a few examples of tasks that can be used in a non-immutable playbook:

* `apt`: Used to install and configure packages.
* `package`: Used to install and configure packages.
* `service`: Used to manage services.
* `file`: Used to copy files.
* `template`: Used to render templates.

Note: These are basic examples and you should customize them according to your needs.
