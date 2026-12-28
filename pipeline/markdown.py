"""Markdown helpers shared by the report modules."""


def markdown_table(headers: list[str], rows: list[tuple[str | int, ...]]) -> list[str]:
    """Return the lines of a Markdown table, followed by a blank line.

    Args:
        headers: Column titles.
        rows: One tuple of cells per row.

    Returns:
        Markdown lines.
    """
    lines = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in rows]
    return [*lines, ""]
