# Architecture overview

[app/main.py](../app/main.py) is the application entry point.
[app/database.py](../app/database.py) owns the database wiring. Look under
[app/routers](../app/routers) for endpoint definitions and
[app/services](../app/services) for reusable domain behavior. The
[admin directory](../admin) contains the administrative UI; the
[CLI](../cli) is packaged separately.

For development, use [Day 2](tutorials/SECOND-STEPS.md) to trace a
read-only flow and review synthetic fixture results before changing it.
This repository map describes source, not a deployed topology.
