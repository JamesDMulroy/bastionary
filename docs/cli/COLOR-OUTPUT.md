# COLOR-OUTPUT

The `--color` option controls the color output of the tool.
## Options

* `auto`: automatically detect and use colors if supported
* `always`: always display colored output
* `never`: never display colored output

## ANSI vs Win-console

* On Windows, the `ansi` terminal is not always supported. To use the `--color` option on Windows, the following must be set in your terminal:

    ```bash
    set ANSI_XTERM_COLOR=true
    export ANSI_XTERM_COLOR=true
    set WIN_COLOR=true
    export WIN_COLOR=true
    ```
* On Windows, if none of these are set, the tool will default to using the `conpty` terminal, which is a Windows-specific ANSI-compatible terminal.

## Accessibility

* The `--color` option can be controlled using the `--color=auto` option, which can be useful for accessibility reasons.

## Examples

```bash
# Turn off colored output
doco init --color=never
# Turn on colored output
doco init --color=always
