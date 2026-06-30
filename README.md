# lastcmd

Copy the last command and its terminal output from xonsh.

`lastcmd` installs a xontrib that records commands through xonsh's native
`on_postcommand` hook. The short command is `lnc`, for "last N commands".

```xsh
lnc -n1
lnc -n8
lnc --print
```

## Install

From a checkout:

```xsh
xpip install . --force-reinstall
xontrib load lastcmd
```

Add this to `~/.xonshrc` to load it in every shell:

```xsh
xontrib load lastcmd
```

If you previously installed it in editable mode, replace that install:

```xsh
xpip uninstall -y lastcmd
xpip install . --force-reinstall
```

## Usage

Copy the latest command and output:

```xsh
lnc
```

Copy the last eight commands and outputs:

```xsh
lnc -n8
```

Print instead of copying:

```xsh
lnc -n1 --print
```

`lastcmd` is also installed as a longer command name.

## Clipboard

Clipboard detection tries `pbcopy`, `wl-copy`, `xclip`, `xsel`, then
`clip.exe`.

To set the command yourself:

```xsh
$LASTCMD_CLIPBOARD = "pbcopy"
$LASTCMD_CLIPBOARD = "wl-copy"
$LASTCMD_CLIPBOARD = "xclip -selection clipboard"
```

## Output Capture

The xontrib enables xonsh's subprocess output capture:

```xsh
$XONSH_CAPTURE_ALWAYS = True
```

xonsh needs this to expose command output to `on_postcommand`. If you only want
command recording without output capture, set this before loading the xontrib:

```xsh
$LASTCMD_CAPTURE_OUTPUT = False
xontrib load lastcmd
```

## Storage

Records are stored as JSON lines under:

1. `$LASTCMD_HOME`
2. `$XDG_DATA_HOME/lastcmd`
3. `~/.local/share/lastcmd`

## License

MIT
