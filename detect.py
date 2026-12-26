def parse(text):
    """Return lines, title, author, heading candidates and likely headings."""
    lines = [l.strip() for l in text.replace("\ufeff", "").splitlines()]
    while lines and not lines[0]:
        lines.pop(0)
    if not lines:
        return [], "", "", [], []
    title, _, author = lines[0].partition(" - ")
    short = [i for i in range(1, len(lines)) if 0 < len(lines[i]) <= 70]
    likely = [i for i in short
              if not lines[i].endswith((",", ":", ";", ".", "?"))
              and not lines[i - 1]
              and (i + 1 == len(lines) or not lines[i + 1])]
    return lines, title.strip(), author.strip(), short, likely