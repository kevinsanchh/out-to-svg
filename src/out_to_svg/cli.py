from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .capture import capture_command
from .render import RenderOptions, render_svg, write_png


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        parser.error("missing command to capture")
    if args.height and not args.width:
        parser.error("--height requires --width")

    output_path = _output_path(args.output, args.format)
    output_format = _output_format(args.format, output_path)

    try:
        capture = capture_command(
            command,
            cwd=str(Path.cwd()),
            columns=args.cols or _columns_from_width(args.width, args.font_size),
        )
    except FileNotFoundError:
        print(f"ots: command not found: {command[0]}", file=sys.stderr)
        return 127

    options = RenderOptions(
        width=args.width,
        height=args.height,
        font_size=args.font_size,
        font_family=args.font_family,
        theme=args.theme,
        window=args.window,
    )
    svg = render_svg(capture.output, options)

    try:
        if output_format == "svg":
            output_path.write_text(svg, encoding="utf-8")
        else:
            write_png(capture.output, options, output_path)
    except RuntimeError as exc:
        print(f"ots: {exc}", file=sys.stderr)
        return 2

    print(f"Saved {output_path}")
    return capture.returncode


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ots",
        description="Run a terminal command and save its colored output as SVG or PNG.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output file path. Defaults to terminal-output.svg or terminal-output.png.",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=("svg", "png"),
        help="Output format. Inferred from --output extension when possible.",
    )
    parser.add_argument("--width", type=_positive_int, help="Output width in pixels.")
    parser.add_argument(
        "--height",
        type=_positive_int,
        help="Output height in pixels. Requires --width.",
    )
    parser.add_argument(
        "--font-size",
        type=_positive_int,
        default=16,
        help="Terminal font size in pixels.",
    )
    parser.add_argument(
        "--font-family",
        default="SFMono-Regular, Consolas, Liberation Mono, Menlo, monospace",
        help="CSS font-family value for SVG text.",
    )
    parser.add_argument(
        "--cols",
        type=_positive_int,
        help="Pseudo-terminal column width for the captured command.",
    )
    parser.add_argument(
        "--theme",
        choices=("dark", "light"),
        default="dark",
        help="SVG color theme.",
    )
    parser.add_argument(
        "--window",
        action="store_true",
        help="Render with terminal-style window chrome and background.",
    )
    parser.add_argument(
        "--no-window",
        action="store_false",
        dest="window",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="Command and arguments to capture.",
    )
    return parser


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return parsed


def _output_path(output: Path | None, output_format: str | None) -> Path:
    if output:
        return output
    suffix = output_format or "svg"
    return Path.cwd() / f"terminal-output.{suffix}"


def _output_format(output_format: str | None, output_path: Path) -> str:
    if output_format:
        return output_format
    suffix = output_path.suffix.lower().lstrip(".")
    if suffix in {"svg", "png"}:
        return suffix
    return "svg"


def _columns_from_width(width: int | None, font_size: int) -> int:
    if not width:
        return 160
    return max(20, int(width / (font_size * 0.62)))


if __name__ == "__main__":
    raise SystemExit(main())
