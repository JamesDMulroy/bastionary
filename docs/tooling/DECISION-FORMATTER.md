# Decision Formatter Configuration

This file documents the settings used to customize the behavior of the `decision-formatter` tool in the `Bastionary` project.

## Prettier Configuration

The Prettier settings used are:

* **Config Location:** `.prettier.config.js` in the root directory of the project
* **Options:**
	+ `trailingComma:** true**
	+ `jsxBracketSpacing:** true**
	+ `tabWidth:** 4**
	+ **printWidth:** 120**
	+ **singleQuote:** true**
	+ **jsxSingleQuote:** true**

## Drift Configuration

The Drift settings used are:

* **Config Location:** `.drift.json` in the root directory of the project
* **Options:**
	+ `enabled:** true**
	+ `reportInterval:** 10000**
	+ `reportPath:** ./reports**

## RUSTfmt Configuration

The RUSTfmt settings used are:

* **Config Location:** `.rustfmt.toml` in the root directory of the project
* **Options:**
	+ `config:** {
	+ `"rustfmt.reformatOnSave:** true**`
	+ `"rustfmt.config:** {"max_length:** 100**"}**"
	+ `"rustfmt.printWidth:** 120**"}
	}
