import re


def in_numbered_list(lines, i):
    """True if this is '20. ...' and '19.' or '21.' is nearby."""
    m = re.match(r"(\d+)\.", lines[i])
    if not m:
        return False
    n = int(m[1])
    near = " ".join(lines[max(0, i - 4):i] + lines[i + 1:i + 5])
    return any(re.search(rf"(?<!\d){k}\. ", near) for k in (n - 1, n + 1) if k > 0)


def heads_a_list(lines, i):
    """True if the next non-blank line is a numbered item."""
    after = next((l for l in lines[i + 1:] if l), "")
    return bool(re.match(r"\d+\. ", after))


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
              and not lines[i].startswith("(")
              and not in_numbered_list(lines, i)
              and not heads_a_list(lines, i)
              and not lines[i - 1]
              and (i + 1 == len(lines) or not lines[i + 1])]
    return lines, title.strip(), author.strip(), short, likely