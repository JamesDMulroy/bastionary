# Console typography

The hosted console pages load [app/static/fonts/fonts.css](../../app/static/fonts/fonts.css),
which self-hosts two variable fonts (no third-party font requests):

- **Inter** for body and interface text, falling back to `system-ui, sans-serif`.
- **JetBrains Mono** for code, keys and identifiers.

Both are under the SIL Open Font License; see the `LICENSE-*.txt` files in the
same folder. Sizes and line heights come from Tailwind utility classes in
[app/static/tailwind.css](../../app/static/tailwind.css).
