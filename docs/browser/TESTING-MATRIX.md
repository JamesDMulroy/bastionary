# Browser verification matrix

[Support policy](SUPPORT-POLICY.md) defines intended coverage. It is not
evidence of an actual run. Results below are **unverified** pending a
receipt with candidate revision, fixture identity, browser version,
viewport, input mode, steps, and actual observed result.

| Isolated fixture | Observe | Result |
| --- | --- | --- |
| Dashboard, active count zero and error | Zero is distinct from unavailable | Not run |
| Applications, populated then empty | Cards/table and empty state agree | Not run |
| Licenses, global total plus filtered list | Table filter does not change the global total | Not run |
| Narrow viewport with keyboard | Toggle, Escape and focus restoration work | Not run |

Plan one desktop and one narrow viewport per browser in scope. Run
against synthetic data; capture the outcome, including any blocked runs,
rather than turning the support policy into a pass list.
