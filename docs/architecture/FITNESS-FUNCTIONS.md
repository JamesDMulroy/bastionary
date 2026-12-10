### FITNESS-FUNCTIONS

**Layering checks**

*   `check_layers`
    *   Check if layers are correctly ordered
    *   Check if each layer has a clear responsibility

**Dependency direction checks**

*   `check_dependencies`
    *   Check if all layers only depend on layers below them
    *   Check if no layers depend on layers above them

**Complexity ceilings checks**

*   `check_complexity`
    *   Check if no layer has more than 3 dependencies
    *   Check if no class has more than 5 methods

**Artifact count checks**

*   `check_artifact_count`
    *   Check if the number of artifacts matches the expected number

**Code structure checks**

*   `check_code_structure`
    *   Check if all classes are correctly named
    *   Check if all methods are correctly named and follow camel case

**Commit message checks**

*   `check_commit_message`
    *   Check if commit messages follow a specific format
    *   Check if commit messages are less than 80 characters

Note: these checks are not exhaustive and should be updated/modified according to project-specific requirements.
