# Branch protection

`main` is the only long-lived branch and is what releases are cut from. Direct pushes to `main` are for the maintainer only. Force pushes and branch deletion on `main` are not allowed. Changes from others arrive as pull requests and need the maintainer's review. A pull request merges only when the test suite passes. Every commit published on `main` carries a passing `security-review` commit status, and the mirror copies only commits that carry it. Release tags `v*` are never moved or deleted.

## Setting it up on your own forge

In the repository settings, add a branch rule for `main` with push restricted to maintainers, force-push off, required status checks on, and required approvals set to 1.
