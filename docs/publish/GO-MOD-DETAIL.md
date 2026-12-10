### Bastionary

#### Go Module

Bastionary is a tool to generate Markdown README documentation from Go projects.

#### Installation

You can install it using the following command:
```bash
go get -u golang.org/x/empie
#### Usage

You can use `go run` to generate Markdown documentation for your module.

#### Configuration

Bastionary uses GoReleaser, which provides a configuration file in TOML. Here is an example:
```toml
[module]
name = "my-module"
version = "1.0"
#### Publishing

To publish your module, you can use the `go publish` command with the `--modver` flag:
go publish --modver
This will create a new version of your module with a semver tag.

#### Directives

You can use directives in your configuration file to customize the Markdown documentation. Here is an example:
```toml
[directives]
description = "This is a description of my module."
#### URL

You can specify a custom URL for your documentation using the `url` directive:
```toml
[directives]
url = "https://example.com/my-module/README.md"
#### Vanity URL

You can specify a custom vanity URL for your module using the `vanity_url` directive:
```toml
[directives]
vanity_url = "my-module.example.com"
#### Tagging

You can specify a custom tag for your version using the `tag` directive:
```toml
[directives]
tag = "v1.0"
#### Retract Directive

You can retract a directive using the `retract` directive:
```toml
[directives]
retract = ["description"]
This will retract the description directive.
