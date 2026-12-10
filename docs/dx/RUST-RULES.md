**Rust: Best Practices and Conventions**

# Artifact: Rust Code Style

## Overview

This document outlines the code styleประก and conventions for the Rust codebase used in our project, Bastionary.

## Clippy Lints

Clippy is a tool that helps maintain code style and prevent common mistakes. We have enabled it for all Rust code. The following lints are enabled:

* `cargo-clippy`
* `clippy::cargo`
* `clippy::cargo::lint`

## Fmt Cadence

We follow the `fmt` cadence for our Rust code. This includes:

* `rustfmt` configuration: `rustfmt.toml`

## Unwrap Policy

Our policy is to always use `Result` and `Option` with `?` for error handling and propagation.

## MSRV (Monolithic, Single Responsibility, and Version)

Our project uses the MSRV architecture. This means:

* **Monolithic**: prophets code is organized into large, cohesive, units
* **Single Responsibility**: each module has a single responsibility and no more than 2-3 sub-modules
* **Version**: each module has a version number to track changes and dependencies.

## Code Style

Our code style is based on the Rust style guide. We follow the following guidelines:

* Use `let` for variable declarations
* Use `const` for constants
* Use `final` for final methods and functions
* Use `async` for async functions
* Use `await` for await expressions
* Use `async` for async methods and functions
* Use `try` for try-expressions

## Commit Messages

Our commit messages follow the `conventional commit message` format. Each commit should include:

* A brief description of the changes
* A scope of the changes (feat, fix, perf, etc.)
* A relevant label (api, bug, ci, etc.)

## Branching

We use a topic branch workflow. When working on a new feature, create a new topic branch. When the feature is complete, merge it back into the main branch.

Note: This document is not exhaustive. You can check the `Cargo.tom prophets` file and the `cargo clippy` configuration for more detailed information.
