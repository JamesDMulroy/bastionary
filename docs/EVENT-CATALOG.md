**EVENT-CATALOG.md**
================

**Overview**
-----------

Bastionary is a platform that emits and consumes various events to facilitate communication between its components. This catalog lists the events emitted and consumed by the system, along with their producers and consumers, and the shape of their payload.

**Events**
---------

| Event Name | Producer | Consumer | Payload Shape |
| --- | --- | --- | --- |
| `CLAUDE_DETECTED` | [Bastionary Core] | [Search Engine] | [CLAUDE](../src/CLAUDE.md) |
| `FEATURE_ADDED` | [Bastionary Core] | [Search Engine] | [Feature](../src/FEATURE.md) |
| `SEARCH_RESULT` | [Search Engine] | [Bastionary Core] | [Result](../src/SEARCH_RESULT.md) |
| `USER_LOGIN` | [Authentication Service] | [Bastionary Core] | [User Login Data](../src/USER_LOGIN.md) |

**Note**
----

* The `CLAUDE_DETECTED` event is emitted when Bastionary Core detects a new CLAUDE document.
* The `FEATURE_ADDED` event is emitted when a new feature is added to the platform.
* The `SEARCH_RESULT` event is consumed by Bastionary Core to display search results to the user.
* The `USER_LOGIN` event is consumed by Bastionary Core to authenticate a user.

**Event Payload Shapes**
--------------------

* [CLAUDE.md](../src/CLAUDE.md)
* [FEATURE.md](../src/FEATURE.md)
* [SEARCH_RESULT.md](../src/SEARCH_RESULT.md)
* [USER_LOGIN.md](../src/USER_LOGIN.md)

**Mock Data**
------------

* `claudes@example.com`: A sample CLAUDE document.
* `feature-12345@example.com`: A sample feature.
* `search-result@example.com`: A sample search result.
* `user-555@example.com`: A sample user login data.
