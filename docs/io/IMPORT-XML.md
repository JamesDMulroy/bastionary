`# IMPORT-XML documentation

## Overview

The IMPORT-XML utility for Bastion is a command-line tool that imports various data formats, including XML, into Bastion.
It provides several features for improved XML import, validation, and processing.

## Usage

The IMPORT-XML utility can be used in various scenarios, such as:

*   Validating and importing XML files
*   Handling namespace conflicts and resolving them through namespace mapping
*   Detecting and handling character encoding issues

### Options

| Flag | Description | Default Value |
| --- | --- | --- |
| `--validate` | Validate the XML file | `false` |
| `--namespace-map` | Map namespace prefixes |  |
| `--encoding` | Specify character encoding | `utf-8` |
| `--max-document-size` | Set maximum document size | `1000000` |

## Example Usage

To use IMPORT-XML, navigate to the project directory and run the following command:

```bash
import-xml --validate --namespace-map=nsmap.xml --encoding=latin1 input.xml

### XSD Validation

The IMPORT-XML utility can validate XML files against XSD (XML Schema Definition) schemas.
To enable XSD validation, use the `--validate` flag.

### Namespace Handling

The IMPORT-XML utility can handle namespace conflicts by mapping them through a namespace map file.
To specify the namespace map file, use the `--namespace-map` flag.

### Encoding Detection

The IMPORT-XML utility can detect character encoding automatically.
However, you can also specify the encoding using the `--encoding` flag.

### Max Document Size

The IMPORT-XML utility has a maximum document size limit.
To set the maximum document size, use the `--max-document-size` flag.

### Artifact Installation

To install the IMPORT-XML utility, run the following command:

```bash
npm install import-xml

### Artifact Usage

To use the IMPORT-XML artifact, execute the following command:

```bash
import-xml --validate input.xml
