from __future__ import annotations

from dataclasses import dataclass
from html import escape
import math
from pathlib import Path

from .ansi import Span, parse_ansi


THEMES = {
    "dark": {
        "foreground": "#f8f9fa",
        "background": "#101317",
        "chrome": "#20252b",
        "muted": "#8b949e",
    },
    "light": {
        "foreground": "#24292f",
        "background": "#ffffff",
        "chrome": "#f1f3f5",
        "muted": "#6e7781",
    },
}


@dataclass(frozen=True)
class RenderOptions:
    width: int | None = None
    height: int | None = None
    font_size: int = 16
    font_family: str = "SFMono-Regular, Consolas, Liberation Mono, Menlo, monospace"
    theme: str = "dark"
    window: bool = False


def render_svg(output: str, options: RenderOptions) -> str:
    lines = parse_ansi(output)
    theme = THEMES[options.theme]
    layout = _layout(lines, options)
    line_height = layout["line_height"]
    char_width = layout["char_width"]
    padding_x = layout["padding_x"]
    top_offset = layout["top_offset"]
    natural_width = layout["natural_width"]
    natural_height = layout["natural_height"]
    width = layout["width"]
    height = layout["height"]
    scale = min(width / natural_width, height / natural_height)
    content_width = natural_width * scale
    content_height = natural_height * scale
    offset_x = (width - content_width) / 2
    offset_y = (height - content_height) / 2

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        "<defs>",
        "<style>",
        "text { dominant-baseline: text-before-edge; white-space: pre; }",
        ".cell { shape-rendering: crispEdges; stroke: none; }",
        "</style>",
        "</defs>",
        f'<g transform="translate({offset_x:.2f} {offset_y:.2f}) scale({scale:.5f})">',
    ]

    if options.window:
        parts.insert(-1, f'<rect width="100%" height="100%" fill="{theme["background"]}"/>')
        parts.extend(_window_chrome(natural_width, natural_height, theme))

    y = top_offset
    for line in lines:
        x = padding_x
        for span in line:
            decoration = ' text-decoration="underline"' if span.style.underline else ""
            weight = ' font-weight="700"' if span.style.bold else ""
            style = ' font-style="italic"' if span.style.italic else ""
            fill = span.style.foreground or theme["foreground"]
            text_start: float | None = None
            text_buffer: list[str] = []
            for char in span.text:
                if span.style.background:
                    parts.append(
                        _cell_rect(
                            x,
                            y,
                            char_width,
                            line_height,
                            span.style.background,
                        )
                    )
                if char == "█":
                    if text_buffer:
                        parts.extend(
                            _text_cells(
                                "".join(text_buffer),
                                text_start if text_start is not None else x,
                                y,
                                fill,
                                options,
                                weight + style + decoration,
                                char_width,
                            )
                        )
                        text_buffer = []
                        text_start = None
                    parts.append(
                        _cell_rect(x, y, char_width, line_height, fill)
                    )
                else:
                    if text_start is None:
                        text_start = x
                    text_buffer.append(char)
                x += char_width
            if text_buffer:
                parts.extend(
                    _text_cells(
                        "".join(text_buffer),
                        text_start if text_start is not None else x,
                        y,
                        fill,
                        options,
                        weight + style + decoration,
                        char_width,
                    )
                )
        y += line_height

    parts.extend(["</g>", "</svg>"])
    return "\n".join(parts)


def write_png(output: str, options: RenderOptions, path: Path) -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise RuntimeError(
            "PNG output requires Pillow. Install it with: python -m pip install -e '.[png]'"
        ) from exc

    lines = parse_ansi(output)
    theme = THEMES[options.theme]
    layout = _layout(lines, options)
    line_height = layout["line_height"]
    char_width = layout["char_width"]
    padding_x = layout["padding_x"]
    top_offset = layout["top_offset"]
    natural_width = layout["natural_width"]
    natural_height = layout["natural_height"]
    width = layout["width"]
    height = layout["height"]

    background = theme["background"] if options.window else (0, 0, 0, 0)
    image = Image.new("RGBA", (natural_width, natural_height), background)
    draw = ImageDraw.Draw(image)
    font = _font(ImageFont, options.font_size)
    bold_font = _font(ImageFont, options.font_size, bold=True)

    if options.window:
        radius = 8
        draw.rounded_rectangle(
            (0, 0, natural_width, natural_height),
            radius=radius,
            fill=theme["background"],
        )
        draw.rounded_rectangle(
            (0, 0, natural_width, 34), radius=radius, fill=theme["chrome"]
        )
        draw.rectangle((0, 26, natural_width, 38), fill=theme["chrome"])
        draw.ellipse((13, 12, 23, 22), fill="#ff5f56")
        draw.ellipse((31, 12, 41, 22), fill="#ffbd2e")
        draw.ellipse((49, 12, 59, 22), fill="#27c93f")

    y = top_offset
    for line in lines:
        x = padding_x
        for span in line:
            fill = span.style.foreground or theme["foreground"]
            text_start: float | None = None
            text_buffer: list[str] = []
            for char in span.text:
                if span.style.background:
                    _draw_cell(draw, x, y, char_width, line_height, span.style.background)
                if char == "█":
                    if text_buffer:
                        _draw_text(
                            draw,
                            "".join(text_buffer),
                            text_start if text_start is not None else x,
                            y,
                            fill,
                            bold_font if span.style.bold else font,
                            options,
                            span.style.underline,
                            char_width,
                        )
                        text_buffer = []
                        text_start = None
                    _draw_cell(draw, x, y, char_width, line_height, fill)
                else:
                    if text_start is None:
                        text_start = x
                    text_buffer.append(char)
                x += char_width
            if text_buffer:
                _draw_text(
                    draw,
                    "".join(text_buffer),
                    text_start if text_start is not None else x,
                    y,
                    fill,
                    bold_font if span.style.bold else font,
                    options,
                    span.style.underline,
                    char_width,
                )
        y += line_height

    if (width, height) != (natural_width, natural_height):
        resampling = getattr(Image, "Resampling", Image).LANCZOS
        image = image.resize((width, height), resampling)
    image.save(path)


def _line_length(line: list[Span]) -> int:
    return sum(len(span.text) for span in line)


def _layout(lines: list[list[Span]], options: RenderOptions) -> dict[str, int | float]:
    line_height = math.ceil(options.font_size * 1.35)
    char_width = options.font_size * 0.62
    padding_x = 24 if options.window else 0
    padding_bottom = 24 if options.window else 0
    top_offset = 52 if options.window else 0
    max_columns = max((_line_length(line) for line in lines), default=1)
    natural_width = max(1, math.ceil(max_columns * char_width + padding_x * 2))
    natural_height = max(1, top_offset + len(lines) * line_height + padding_bottom)
    width = options.width or natural_width
    height = options.height or (
        math.ceil(width * natural_height / natural_width)
        if options.width
        else natural_height
    )
    return {
        "line_height": line_height,
        "char_width": char_width,
        "padding_x": padding_x,
        "top_offset": top_offset,
        "natural_width": natural_width,
        "natural_height": natural_height,
        "width": width,
        "height": height,
    }


def _text_cells(
    text: str,
    x: float,
    y: float,
    fill: str,
    options: RenderOptions,
    style_attrs: str,
    char_width: float,
) -> list[str]:
    return [
        _text_element(char, x + index * char_width, y, fill, options, style_attrs, char_width)
        for index, char in enumerate(text)
    ]


def _text_element(
    text: str,
    x: float,
    y: float,
    fill: str,
    options: RenderOptions,
    style_attrs: str,
    char_width: float,
) -> str:
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" fill="{fill}" '
        f'font-size="{options.font_size}" font-family="{escape(options.font_family)}" '
        f'textLength="{len(text) * char_width:.2f}" '
        'lengthAdjust="spacingAndGlyphs"'
        f"{style_attrs}>{escape(text)}</text>"
    )


def _cell_rect(x: float, y: float, width: float, height: float, fill: str) -> str:
    bleed = 0.35
    return (
        f'<rect class="cell" x="{x - bleed:.2f}" y="{y - bleed:.2f}" '
        f'width="{width + bleed * 2:.2f}" height="{height + bleed * 2:.2f}" '
        f'fill="{fill}" shape-rendering="crispEdges"/>'
    )


def _draw_cell(
    draw: object,
    x: float,
    y: float,
    width: float,
    height: float,
    fill: str,
) -> None:
    bleed = 0.35
    draw.rectangle((x - bleed, y - bleed, x + width + bleed, y + height + bleed), fill=fill)


def _draw_text(
    draw: object,
    text: str,
    x: float,
    y: float,
    fill: str,
    font: object,
    options: RenderOptions,
    underline: bool,
    char_width: float,
) -> None:
    draw.text((x, y), text, fill=fill, font=font)
    if underline:
        underline_y = y + options.font_size + 2
        draw.line((x, underline_y, x + len(text) * char_width, underline_y), fill=fill)


def _font(image_font: object, size: int, bold: bool = False) -> object:
    names = [
        "/System/Library/Fonts/Menlo.ttc",
        "/Library/Fonts/Menlo.ttc",
        "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf",
    ]
    for name in names:
        try:
            return image_font.truetype(name, size=size)
        except OSError:
            continue
    try:
        return image_font.load_default(size=size)
    except TypeError:
        return image_font.load_default()


def _window_chrome(width: int, height: int, theme: dict[str, str]) -> list[str]:
    return [
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="8" fill="{theme["background"]}"/>',
        f'<rect x="0" y="0" width="{width}" height="34" rx="8" fill="{theme["chrome"]}"/>',
        f'<rect x="0" y="26" width="{width}" height="12" fill="{theme["chrome"]}"/>',
        '<circle cx="18" cy="17" r="5" fill="#ff5f56"/>',
        '<circle cx="36" cy="17" r="5" fill="#ffbd2e"/>',
        '<circle cx="54" cy="17" r="5" fill="#27c93f"/>',
        f'<text x="{width - 24}" y="11" fill="{theme["muted"]}" font-size="11" '
        'text-anchor="end" font-family="SFMono-Regular, Consolas, monospace">ots</text>',
    ]
