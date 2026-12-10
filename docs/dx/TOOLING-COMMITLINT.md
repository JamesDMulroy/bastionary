`# commitlint config

## Commit Messages
### Scope
- All commits are scoped to "docs/dx/TOOLING-COMMITLINT.md" by default

## Ruleset
- All changes must be described in present tense
- All changes must be described in imperative tense
- All commit messages must start with a capital letter
- Maximum 80 characters in first line
- Maximum 2 blank lines between paragraphs
- Maximum 2 blank lines between title and body
- Maximum 72 characters in body
- Maximum 10 body lines
- Maximum 10 header lines
- No trailing blank line
- No commit message with only title
- No commit message with no title
- No commit message with only blank lines
- No commit message with 2 blank lines before title
- No commit message with 2 blank lines after title

## Example
### Correct
`feat: Fix bug in dx/TOOLING-COMMITLINT.md

This is a commit message that follows the rules`

### Incorrect
`fix: Fix bug in dx/TOOLING-COMMITLINT.md`

`feat: Fix bug in dx/TOOLING-COMMITLINT.md

This is a commit message that has too much lines
This is a commit message that has no title`

### Correct
`feat: Fix bug in dx/TOOLING-COMMITLINT.md

This is a commit message with maximum 10 lines`

### Incorrect
`feat: Fix bug in dx/TOOLING-COMMITLINT.md

This is a commit message with more than 10 lines.
This is another line.
This is another line.`
