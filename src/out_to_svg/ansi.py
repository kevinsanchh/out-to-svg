from __future__ import annotations

from dataclasses import dataclass, replace
import re


CSI_RE = re.compile(r"\x1b\[([0-?]*)([ -/]*)([@-~])")
OSC_RE = re.compile(r"\x1b\].*?(?:\x07|\x1b\\)")
ESC_RE = re.compile(r"\x1b[@-_]")
CHA_RE = re.compile(r"\x1b\[[0-9;?]*G")
EL_RE = re.compile(r"\x1b\[[0-9;?]*K")

STANDARD_COLORS = {
    30: "#1f2328",
    31: "#ff6b6b",
    32: "#51cf66",
    33: "#ffd43b",
    34: "#74c0fc",
    35: "#da77f2",
    36: "#66d9e8",
    37: "#f8f9fa",
    90: "#868e96",
    91: "#ff8787",
    92: "#69db7c",
    93: "#ffe066",
    94: "#91a7ff",
    95: "#e599f7",
    96: "#99e9f2",
    97: "#ffffff",
}

BACKGROUND_COLORS = {
    40: "#1f2328",
    41: "#ff6b6b",
    42: "#51cf66",
    43: "#ffd43b",
    44: "#74c0fc",
    45: "#da77f2",
    46: "#66d9e8",
    47: "#f8f9fa",
    100: "#868e96",
    101: "#ff8787",
    102: "#69db7c",
    103: "#ffe066",
    104: "#91a7ff",
    105: "#e599f7",
    106: "#99e9f2",
    107: "#ffffff",
}


@dataclass(frozen=True)
class Style:
    foreground: str | None = None
    background: str | None = None
    bold: bool = False
    italic: bool = False
    underline: bool = False


@dataclass(frozen=True)
class Span:
    text: str
    style: Style


def parse_ansi(text: str) -> list[list[Span]]:
    text = OSC_RE.sub("", text.replace("\r\n", "\n"))
    text = CHA_RE.sub("\r", text)
    text = EL_RE.sub("", text)
    text = _collapse_carriage_returns(text)
    lines: list[list[Span]] = [[]]
    style = Style()
    cursor = 0

    for match in CSI_RE.finditer(text):
        if match.start() > cursor:
            _append_text(lines, text[cursor : match.start()], style)
        if match.group(3) == "m":
            style = _apply_sgr(style, _parse_codes(match.group(1)))
        cursor = match.end()

    if cursor < len(text):
        _append_text(lines, text[cursor:], style)

    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return lines or [[]]


def _parse_codes(raw: str) -> list[int]:
    if raw == "":
        return [0]
    parts = re.split(r"[;:]", raw)
    codes: list[int] = []
    for part in parts:
        if part == "":
            continue
        try:
            codes.append(int(part))
        except ValueError:
            continue
    return codes or [0]


def _append_text(lines: list[list[Span]], chunk: str, style: Style) -> None:
    chunk = _clean_text(chunk)
    parts = chunk.split("\n")
    for index, part in enumerate(parts):
        if index:
            lines.append([])
        if part:
            lines[-1].append(Span(part, style))


def _collapse_carriage_returns(text: str) -> str:
    return "\n".join(line.split("\r")[-1] for line in text.split("\n"))


def _clean_text(text: str) -> str:
    text = ESC_RE.sub("", text)
    return "".join(char for char in text if _is_xml_char(char))


def _is_xml_char(char: str) -> bool:
    codepoint = ord(char)
    return (
        codepoint == 0x09
        or codepoint == 0x0A
        or codepoint == 0x0D
        or 0x20 <= codepoint <= 0xD7FF
        or 0xE000 <= codepoint <= 0xFFFD
        or 0x10000 <= codepoint <= 0x10FFFF
    )


def _apply_sgr(style: Style, codes: list[int]) -> Style:
    index = 0
    while index < len(codes):
        code = codes[index]
        if code == 0:
            style = Style()
        elif code == 1:
            style = replace(style, bold=True)
        elif code == 3:
            style = replace(style, italic=True)
        elif code == 4:
            style = replace(style, underline=True)
        elif code == 22:
            style = replace(style, bold=False)
        elif code == 23:
            style = replace(style, italic=False)
        elif code == 24:
            style = replace(style, underline=False)
        elif code == 39:
            style = replace(style, foreground=None)
        elif code == 49:
            style = replace(style, background=None)
        elif code in STANDARD_COLORS:
            style = replace(style, foreground=STANDARD_COLORS[code])
        elif code in BACKGROUND_COLORS:
            style = replace(style, background=BACKGROUND_COLORS[code])
        elif code in (38, 48) and index + 2 < len(codes):
            color, consumed = _parse_extended_color(codes[index + 1 :])
            if color:
                style = replace(
                    style,
                    foreground=color if code == 38 else style.foreground,
                    background=color if code == 48 else style.background,
                )
                index += consumed
        index += 1
    return style


def _parse_extended_color(codes: list[int]) -> tuple[str | None, int]:
    mode = codes[0]
    if mode == 5 and len(codes) >= 2:
        return _xterm_256(codes[1]), 2
    if mode == 2 and len(codes) >= 4:
        red, green, blue = (max(0, min(255, value)) for value in codes[1:4])
        return f"#{red:02x}{green:02x}{blue:02x}", 4
    return None, 0


def _xterm_256(value: int) -> str:
    value = max(0, min(255, value))
    if value < 16:
        base = [
            "#000000",
            "#800000",
            "#008000",
            "#808000",
            "#000080",
            "#800080",
            "#008080",
            "#c0c0c0",
            "#808080",
            "#ff0000",
            "#00ff00",
            "#ffff00",
            "#0000ff",
            "#ff00ff",
            "#00ffff",
            "#ffffff",
        ]
        return base[value]
    if value < 232:
        value -= 16
        red = value // 36
        green = (value % 36) // 6
        blue = value % 6
        levels = [0, 95, 135, 175, 215, 255]
        return f"#{levels[red]:02x}{levels[green]:02x}{levels[blue]:02x}"
    gray = 8 + (value - 232) * 10
    return f"#{gray:02x}{gray:02x}{gray:02x}"
