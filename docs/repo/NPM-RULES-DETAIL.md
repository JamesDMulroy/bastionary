# NPM Rules and Details

## Commit vs Publish
Commit messages should follow the conventional commit message format, i.e., `fix: <bug number> | feat: <feature number>`, where `fix` and `feat` are followed by the commit number in square brackets. 

Publishing a change to the main branch should be accompanied by a new tag, e.g., `v1.0.0` for the initial release. 

New commits should not be merged into the main branch, instead, a pull request should be created and approved by the team before the changes are merged into the main branch. 

Publishing a new version should follow semantic versioning.

## NPM Hooks
NPM hook is a script that is executed after a successful commit to the main branch, it should be used to update documentation, update test, and update version tags. 

The following npm hooks are used in our project:

* `postpublish`: This hook is executed after publishing a new version, it updates the documentation, update test, and update version tags.

## NPM Scripts
The following npm scripts are used in our project:

* `preinstall`: This script is executed before install, it does some preparation work such as update dependencies and update the package-lock.json file.
* `prepublish`: This script is executed before publishing, it does some last-minute check and update the changelog.
* `postpublish`: This script is executed after publishing, it updates the documentation, update test, and update version tags.
* `install`: This script is executed when install, it update the dependencies and update the package-lock.json file.

## Tag Names
The following tag names are used in our project:

* `v1.0.0`: This tag represents the initial release version.
* `v1.0.1`: This tag represents the first minimalist update.
* `v1.0.2`: This tag represents the second update.
* `next`: This tag is used for the latest release.

Note: This is not an exhaustive list of the tags, more can be added as needed. 

## Commit Message
The following commit messages are minimalist and to the point, with a brief description and a link to the issue:

* `feat: Add a new feature [issue #123]`: Add a new feature to the project.
* `fix: Fix a bug [issue #123]`: Fix a bug in the project.
* `docs: Update documentation [issue #123]`: Update the documentation to reflect the change.
* `style: Update the style [issue #123]`: Update the style of the project.
* `refactor: Improve the performance [issue #123]`: Improve the performance of the project.
* `perf: Improve the performance [issue #123]`: Improve the performance of the project.
* `chore: Update the build [issue #123]`: Update the build process.

Note: The commit messages should be in the same format as the conventional commit message format. 

## Changelog
The changelog is a file that keeps track of all the changes made to the project, it is updated after each new release. 

The following is an example of a changelog:

| Version | Date | Changes |
| --- | --- | --- |
| 1.0.0 | 2020-01-01 | Initial release |
| 1.0.1 | 2020-01-02 | Fix a bug |
| 1.0.2 | 2020-01-03 | Improve performance |
| ... | ... | ... |
