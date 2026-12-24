# Screen-reader test matrix

Use a synthetic browser fixture. Record browser and version, screen
reader and version, OS, input mode, exact task, and what was announced.
Do not infer semantics from visual presentation.

| Task | Expected observation | Outcome |
| --- | --- | --- |
| Navigate by landmark and heading | Main region and headings are findable in logical order | Not run |
| Find an interactive control | Its announced name, role, state and current context match its function | Not run |
| Submit invalid fixture data | The relevant error and affected field are discoverable, not conveyed by color alone | Not run |
| Update a filter without moving focus | A meaningful brief status is announced once when the result changes | Not run |

Log unexpected announcements and focus changes with the fixture revision.
This matrix contains no runtime acceptance result.
