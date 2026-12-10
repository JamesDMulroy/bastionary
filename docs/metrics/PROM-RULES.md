**Bastionary**
# Prometheus Rule File Conventions

## File Structure

* Each rule file should be named with the following structure: `<name>-rules.yml` where `<name>` is the name of the rule.

## Prometheus Rule

* A rule file should contain one or more rules, each defined as a YAML object with the following structure:

```yaml
name: <rule_name> (required)
match: <metric_query> (required)
evel: <evaluation_level> (one of: { warn, crit })
once: <evaluation_interval> (optional)
for: <evaluatable_interval> (optional)
max_age: <max_age_interval> (optional)
labels (optional)
    - <label_name> <key> <value>

## Examples

See examples of the above structures in the [Bastionary Example Rules](https://example.com).

## Notes

* The rule name should be unique and should describe the rule in a concise way.
* The metric query should be a valid Prometheus query.
* The evaluation level should be either `warn` or `crit`.
* The evaluation interval should be specified in seconds.
* The max age interval should be specified in seconds.
* Labels should be optional and can be used to store additional metadata about the rule.
* The rule file should not contain any redundant information or unnecessary details.
* The file should be kept up-to-date with the latest best practices and standards.

## Rules File Ownership

* A rules file is owned by the team and maintained by the team.
* Each rule file has a single owner, who is responsible for maintaining and updating the file.
* Any changes to a rule file should be reviewed and approved by the team before applying it.
* A team member can request to take ownership of a rule file by asking the current owner for permission.
* Rule files should be kept up-to-date with the latest best practices and standards.

Note: This file is subject to change as the team evolves and adapts to new standards and practices. Always review and test your changes before applying them to production.
