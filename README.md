<p align="center">
  <img src="assets/ots-logo.svg" alt="saw" width="280">
</p>

# out-to-svg

`ots` runs a terminal command, captures its colored output, and writes an SVG.
PNG output is also supported when the optional `png` extra is installed.

Just prepend `ots` to any command to capture its output:

```sh
ots [COMMAND]
```

> **Note:** This project was originally built on and for an Apple silicon Mac.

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
  `terminal-output.png` in the current directory.
- `--format`, `-f`: `svg` or `png`. Inferred from `--output` when possible.
- `--width`: set SVG width. Height is calculated automatically unless
  `--height` is also set.
- `--height`: hard-set output height. Requires `--width`.
- `--font-size`: terminal font size in pixels.
- `--font-family`: monospace font family used in the SVG.
- `--cols`: pseudo-terminal column width for the captured command.
- `--theme`: `dark` or `light`.
- `--window`: render with a terminal-style background and window chrome.

## License

This project is available under the [MIT License](LICENSE).
