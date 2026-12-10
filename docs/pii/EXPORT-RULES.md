**Docs/PII/EXPORT-RULES.md**

# Export Rules

By default, the following rules are applied to exports:

### Included by default

* `*.py`: Python files
* `*.json`: JSON files
* `*.yml`: YAML files

### Excluded by default

* `*.md`: Markdown files
* `*.txt`: Text files
* `*.md5`: MD5 files

### Dev-mode

* In dev mode, the following rules are applied:
	+ `.gitignore` files are not exported
	+ `.env` files are not exported
	+ `.idea` files are not exported
	+ `.vscode` files are not exported

### Redaction Enforcement

* In dev mode, exports are redacted by default. This means that:
	+ Sensitive information is redacted
	+ IP addresses and hostnames are redacted
	+ Email addresses are redacted

### Post-export deletion

* In dev mode, exports are deleted after export. This means that:
	+ Exports are not stored on disk
	+ Exports are not kept in version control

To disable dev mode, set `BASTIONARY_DEVMODE` environment variable to `false`. To change export rules, create a `bastionary.config` file with the following format:
```yml
export:
  include:
    - \*.py
    - \*.json
    - \*.yml
  exclude:
    - \*.md
    - \*.txt
    - \*.md5
  devmode:
    false
  redaction:
    true
  post-export:
    true
Note: This is a sample configuration file. You can modify it as needed to fit your use case.
