### Strict Mode
#### Overview

The `strict-mode` flags are used to enable strict mode for the TypeScript compiler. This is a set of options that can be configured to enable strict checks and warnings for the code. Here are the available options:

#### Strict Mode Flags

* `--noEmit` - Disables the generation of any code.
* `--noResolve` - Disables the resolution of imports.
* `--strictBindir` - Disables the bindir option.
* `--strictFileInPorts` - Disables the fileInPorts option.
* `--strictModuleInPorts` - Disables the moduleInPorts option.
* `--strictModule` - Disables the module option.
* `--strictModuleResolution` - Disables the moduleResolution option.
* `--strictModuleResolution` - Disables the moduleResolution option.
* `--strictModuleReference` - Disables the moduleReference option.
* `--strictModuleReference` - Disables the moduleReference option.
* `--strictModuleExports` - Disables the moduleExports option.
* `--noCheckedTypes` - Disables type checking.
* `--noImplicitThis` - Disables the implicit this option.
* `--strictPropertySignature` - Disables the propertySignature option.
* `--strictFunction` - Disables the function option.
* `--noImplicitAny` - Disables the implicit any option.
* `--strictAny` - Disables the any option.
* `--noInfer` - Disables the infer option.
* `--strictInfer` - Disables the infer option.
* `--strictInferInheritance` - Disables the inferInheritance option.
* `--noFunctionThis` - Disables the functionThis option.
* `--strictNoEmit` - Disables the noEmit option.
* `--strictNoImplicitAny` - Disables the noImplicitAny option.
* `--strictModuleIn` - Disables the moduleIn option.
* `--strictModuleOut` - Disables the moduleOut option.
* `--strictModuleInfer` - Disables the moduleInfer option.
* `--noCheckJs` - Disables the checkJs option.
* `--strictCheckJs` - Disables the checkJs option.
* `--noCheckType` - Disables the checkType option.
* `--strictCheckType` - Disables the checkType option.
* `--strictCheck` - Disables the check option.
* `--strictCheckJs` - Disables the checkJs option.
* `--strictCheckType` - Disables the checkType option.
* `--noImplicitThis` - Disables the implicitThis option.
* `--strictImplicitThis` - Disables the implicitThis option.
* `--strictInfer` - Disables the infer option.
* `--noResolve` - Disables the resolve option.
* `--strictResolve` - Disables the resolve option.
* `--strictBindir` - Disables the bindir option.
* `--noCheck` - Disables the check option.
* `--strictCheck` - Disables the check option.
* `--noCheckStrict` - Disables the checkStrict option.
* `--strictCheckStrict` - Disables the checkStrict option.
* `--noCheckedFiles` - Disables the checkedFiles option.
* `--strictCheckedFiles` - Disables the checkedFiles option.
* `--noEcheck` - Disables the echeck option.
* `--strictEcheck` - Disables the echeck option.
* `--noEcheckStrict` - Disables the echeckStrict option.
* `--strictEcheckStrict` - Disables the echeckStrict option.
* `--noCheckedModules` - Disables the checkedModules option.
* `--strictCheckedModules` - Disables the checkedModules option.
* `--strictModuleResolution` - Disables the moduleResolution option.
* `--noStrictModuleResolution` - Disables the moduleResolution option.
* `--strictStrictModuleResolution` - Disables the moduleResolution option.

#### Exhaustiveness Checks
* `--noCheckedTypes` - Disables type checking.
* `--noImplicitAny` - Disables the implicit any option.
* `--strictNoImplicitAny` - Disables the noImplicitAny option.
* `--strictModuleExports` - Disables the moduleExports option.

#### No Unchecked Indexed Access
* `--noUncheckedIndexedAccess` - Disables unchecked indexed access.

### Example

Here is an example of how to use the `strict-mode` flags:

```bash
tsc --strict --noEmit --noResolve --strictBindir --strictFileInPorts --strictModuleInPorts --strictModule --strictModuleResolution --strictModuleReference --strictModuleExports --noCheckedTypes --noImplicitAny --strictNoImplicitAny --strictModuleIn --strictModuleOut --strictModuleInfer --noCheckJs --strictCheckJs --noCheckType --strictCheckType --strictCheck --strictCheckJs --strictCheckType --noImplicitThis --strictImplicitThis --strictInfer --noResolve --strictResolve --strictBindir --noCheck --strictCheck --noCheckStrict --noCheckedFiles --strictCheckedFiles --noEcheck --strictEcheck --noEcheckStrict --strictEcheckStrict --noCheckedModules --strictCheckedModules --strictModuleResolution --noStrictModuleResolution --strictStrictModuleResolution --noUncheckedIndexedAccess --projectDir=docs/dx/TS-STRICT.md
