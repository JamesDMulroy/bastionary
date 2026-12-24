# Theme source reference

The Admin HTML loads [admin/styles.css](../../admin/styles.css).
Use the existing CSS variables where appropriate: `--bg-body` is the
base surface, `--text-primary` the default text, and `--accent` the
interactive accent. See [Admin colors](../branding/COLOR-SYSTEM.md).

[app/src/identity.css](../../app/src/identity.css) is a separate identity
source, with its own palette and `--font-body`. Do not substitute these
tokens into the Admin pages by name; this reference does not establish
which external surfaces load that file. No theme package or registration
interface is documented here.
