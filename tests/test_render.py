from out_to_svg.cli import _columns_from_width
from out_to_svg.render import RenderOptions, render_svg


def test_default_capture_width_prevents_long_lines_from_wrapping() -> None:
    assert _columns_from_width(None, 16) == 512


def test_long_text_runs_are_locked_to_terminal_cell_width() -> None:
    output = "  " + "A" * 60 + "█" + "B" * 60

    svg = render_svg(output, RenderOptions(font_size=16))

    # Each text run must occupy exactly the same width as the cell grid used
    # for the block rectangle between them, regardless of browser font metrics.
    assert svg.count('textLength="9.92"') == 122
    assert 'lengthAdjust="spacingAndGlyphs"' in svg
    assert 'x="624.96"' in svg


def test_colored_logo_lines_keep_text_length_constraints() -> None:
    output = "\n".join(
        "\x1b[38;2;255;212;0m" + ("x" * 98) + "\x1b[39m" for _ in range(6)
    )

    svg = render_svg(output, RenderOptions(font_size=16))

    assert svg.count('lengthAdjust="spacingAndGlyphs"') == 6 * 98
