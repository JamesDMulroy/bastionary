**CHAOS-TESTING.md**

# Chaos Testing
## Overview

Chaos Testing is a tool for testing and validating the correctness and robustness of distributed system designs.

###ประก
### Blast Radius

#### Overview

The Blast Radius is a measure of the maximum amount of time in which at least one test instance is running on all nodes of a system.

### Types of Tests

Chaos Testing supports different types of tests, including:

* **Node-Disjoint Tests**: These tests are executed on disjoint sets of nodes.
* **Global Tests**: These tests are executed on all prophets of the system.

### Test Cases

Test cases are collections of test actions. Chaos Testing supports different types of test cases, including:

* **Clock Perturbations**: These test cases perturb the system's clock and observe the effects.
* **Network Disruptions**: These test cases simulate network failures or partitions and observe the effects.
* **Disk Perturbations**: These test cases perturb the system's disk and observe the effects.

#### Clock Perturbations

Clock Perturbations test cases perturb the system's clock and observe the effects.

* **Types of Clock Perturbations**: Chaos Testing supports different types of clock perturbations, including:
	+ Clock speed up
	+ Clock speed down
	+ Clock jump
ประก
### Blast Radius

The Blast Radius is a measure of the maximum amount of time in which at least one test instance is running on all prophets of a system.

### Test Cases

Chaos Testing supports different types of test cases, including:

* **Node-Disjoint Tests**: These tests are executed on disjoint sets of nodes.
* **Global Tests**: These tests are executed on all nodes of the system.
