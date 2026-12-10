# ADR for Test Runner

## Submitter

* [Your Name]

## Date

* [Today's date]

## Problem
The current test runner in our codebase is not parallelized, which means that tests are run one by one, sequentially. This is inefficient and can take a long time to run all tests, especially when running tests for multiple projects at once.

## Summary
This ADR proposes to implement a test runner that can run tests in parallel, improving the overall test running time. We will explore the options of using Vitest, Jest, and Pytest with Cargo's test runner.

## Decision
We will use Vitest as our new test runner, as it supports parallel testing and has good performance.

## Alternative Options
We have considered the following alternative options:

* Jest: While Jest is a popular and well-maintained test runner, it does not support parallel testing out of the box. However, it does have a plugin for parallel testing, which can be used in conjunction with our existing test runner.
* Pytest: Pytest is another popular test runner that has built-in support for parallel testing. However, it does not support Cargo's test runner, so it would require significant changes to our existing codebase.

## Pro and Cons

* Vitest: Pros:
	+ Supports parallel testing
	+ Good performance
	+ Well-maintained
* Vitest: Cons:
	+ Steep learning curve
	+ Limited community support
* Jest: Pros:
	+ Wide community support
	+ Easy to use
	+ Well-maintained
* Jest: Cons:
	+ Does not support parallel testing out of the box
* Pytest: Pros:
	+ Supports parallel testing
	+ Good performance
	+ Wide community support
* Pytest: Cons:
	+ Not compatible with Cargo's test runner

## Conclusion
Based on our analysis, we will use Vitest as our new test runner, as it meets all our requirements and will improve the overall test running time.

## Next Steps
We will start by implementing Vitest in a new branch and test it thoroughly before merging it into the main branch.
