`column_ordering: 
  - name
  - description
  - type
  - location
  - date
  - author
  - version

# BOM Strategy

- **No BOM (Byte Order Mark)**:  No BOM is written to the file.

- **UTF-8 BOM**:  A UTF-8 BOM is written to the file. This strategy can be used when the system locale is not set to the UTF-8 locale and you want to make sure that the file can be read correctly.

# Escaping

- **Auto**:  CSV is written with auto-escaped quotes around strings (default).

- **None**:  No escaping is performed on strings.

# Line Endings

- **Auto**:  The line ending is the same as the system line ending.

- **Unix**:  The line ending is `\\n`.

- **Windows**:  The line ending is `\\r\\n`.

# Locale-Aware Decimals

- **Auto**:  The locale-aware decimals are used.

- **Off**:  The locale-aware decimals are not used.

# Locale

- **Auto**:  The system locale is used.

- **Custom**:  A custom locale can be specified. For example: `de_DE.UTF8`, `en_US.UTF8` etc. 

Note:  The custom locale must be specified using the ISO-639 language code, ISO-5891 region code and the charset name.
