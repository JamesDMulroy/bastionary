### CODEOWNERS

This file is used to track ownership and responsibility for specific code paths in the repository.

#### Structure

The format of the file is as follows:

* Each line is a single entry with the following structure:
path/to/code [owner1 owner2 ...]
* The `path/to/code` is the relative path to the code in question.
* The `owner1 owner2 ...` are the names of the owners responsible for the code.

#### Review-Required Paths

To specify that a path requires code reviews, add a `REQ` label to the end of the line, separated by a space:
path/to/code [owner1 owner2 ...] REQ
#### Escalation

If the owner of a path is unavailable and cannot be contacted, the path can be escalated to another owner by adding an `ESC` label to the end of the line, separated by a space:
path/to/code [owner1 owner2 ...] ESC owner3
In this case, `owner3` will be notified of any issues or escalations regarding the path.

#### Example

Here are some examples of entries in this file:
src/main/java [john smith]
src/test/java [jane doe] REQ
src/main/java [john smith] ESC jane doe
