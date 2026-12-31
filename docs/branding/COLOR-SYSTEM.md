# Console colors

The hosted console pages in [app/hosted/](../../app/hosted/) are styled with
Tailwind utility classes compiled into
[app/static/tailwind.css](../../app/static/tailwind.css), plus a few
arbitrary color values in the page markup. These are the values in use:

| Value | Use |
| --- | --- |
| `#0f0c0a` | Page background |
| `#fafafa` | Default text |
| `#e8702a` | Accent: primary buttons, links, checkbox `accent-color` |
| `#f4a56a` | Light accent: headings, highlighted text |
| `#86efac` | Success |
| `#fcd34d` | Warning |
| `#fca5a5` | Error |
| `#7dd3fc` | Information |

Some pages also set the accent as an RGB triplet, `--accent: 232 112 42`, on
`:root`. This page describes the markup; it is not a contrast audit.
