# TYPESCRIPT-RULES.md

Strict-mode flags: 
* `no-implicit-this`
* `no-conditional-in-loop`

### Banned Types

* `any` 
* `unknown`
* `never`

### Naming Conventions

#### Variables

* Use camelCase (e.g., `camelCaseVariable`)
* Avoid single-letter variable names unless they're used as a counter (e.g., `i`, `j`)

#### Functions

* Use camelCase (e.g., `camelCaseFunction`)
* Use a verb as the first word of the function name
* Use parentheses for function calls

#### Class Names

* Use PascalCase (e.g., `PascalCaseClass`)

### Import Rules

* Use ES6 import syntax (e.g., `import { someModule } from 'some-module';`)
* Avoid re-exporting modules from other modules
* Only import what you need
* Use the `as` keyword when importing modules to avoid polluting the global namespace
