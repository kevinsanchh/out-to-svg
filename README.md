# out-to-svg

`ots` runs a terminal command, captures its colored output, and writes an SVG.
PNG output is also supported when the optional `png` extra is installed.

## Setup

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[png]"
```

## Usage

```sh
ots npx --yes oh-my-logo saw dawn --filled
ots --width 1000 npx --yes oh-my-logo saw dawn --filled
ots --width 1000 --height 420 --output logo.svg npx --yes oh-my-logo saw dawn --filled
ots --format png --output logo.png npx --yes oh-my-logo saw dawn --filled
```

Options for `ots` must come before the command. Everything after the first
positional argument is treated as the command to run.

## Options

- `--output`, `-o`: output path. Defaults to `terminal-output.svg` or
  `terminal-output.png` in the current directory. Existing files are not
  overwritten; `ots` saves the next available name like `terminal-output (1).svg`.
- `--format`, `-f`: `svg` or `png`. Inferred from `--output` when possible.
- `--width`: set SVG width. Height is calculated automatically unless
  `--height` is also set.
- `--height`: hard-set output height. Requires `--width`.
- `--font-size`: terminal font size in pixels.
- `--font-family`: monospace font family used in the SVG.
- `--cols`: pseudo-terminal column width for the captured command.
- `--theme`: `dark` or `light`.
- `--window`: render with a terminal-style background and window chrome.
