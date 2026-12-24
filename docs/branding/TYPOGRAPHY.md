# Admin typography

[admin/styles.css](../../admin/styles.css) sets a 14px base on the
document and 1.6 line height on the body. The body stack is the platform
system fonts, followed by Segoe UI, Roboto, Helvetica Neue and sans-serif.
Check the stylesheet for component-specific sizing.

[app/src/identity.css](../../app/src/identity.css) separately declares
Public Sans, Cormorant Garamond and JetBrains Mono tokens. This does not
establish that Admin or any deployed surface loads those fonts.
