# Localizing Bastionary

Checked-in catalogs live in [i18n/](../i18n). Each JSON file is a flat
mapping from keys in [en.json](../i18n/en.json) to string values, such
as `save` and `error_generic`. Preserve key spelling and keep values
valid UTF-8 JSON. Catalogs can be partial; a missing translation is not
proof of any particular runtime fallback.

See the existing regional file names [pt-BR](../i18n/pt-BR.json) and
[zh-CN](../i18n/zh-CN.json). Check a change against the tracked English
key set. A structural check does not verify language quality, deployment,
or that an app actually loads a given source catalog.
