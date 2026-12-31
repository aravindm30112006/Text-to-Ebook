import io, os, re, shutil, subprocess, tempfile, zipfile
from xml.etree import ElementTree
from pathlib import Path
from PIL import Image
from pypdf import PdfReader, PdfWriter
from detect import heads_a_list

LAYOUT = Path(__file__).with_name("layout.tex")
FONTS = Path(__file__).with_name("fonts")   # Baloo Thambi 2

def tex(s):
    special = {"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(special.get(c, "\\" + c if c in "&%$#_{}" else c) for c in s)

def read_docx(data):
    """One block per Word paragraph; Shift+Enter stays as a line break."""
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = ElementTree.fromstring(z.read("word/document.xml"))
    marks = {w + "tab": " ", w + "br": "\n"}
    paras = ("".join((n.text or "") if n.tag == w + "t" else marks.get(n.tag, "")
                     for n in p.iter()).strip() for p in root.iter(w + "p"))
    return "\n\n".join(p for p in paras if p)

def read_doc(data):
    """Old .doc files: LibreOffice converts them to .docx first."""
    office = shutil.which("soffice") or r"C:\Program Files\LibreOffice\program\soffice.exe"
    if not Path(office).exists():
        raise RuntimeError("LibreOffice is needed to read .doc files.")
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "in.doc").write_bytes(data)
        subprocess.run([office, f"-env:UserInstallation={(d / 'profile').as_uri()}",
                        "--headless", "--convert-to", "docx", "--outdir", str(d),
                        str(d / "in.doc")], check=True, capture_output=True, timeout=120)
        return read_docx((d / "in.docx").read_bytes())

def front_pages(fields, note):
    out = ["\\clearpage\\thispagestyle{empty}\\vspace*{1cm}"]
    for label, value in fields:
        out.append(f"\\noindent\\textbf{{{tex(label)} :}} {tex(value)}\\par\\bigskip")
    if note.strip():
        out.append("\\chapter*{புத்தக குறிப்பு}")
        out += [tex(l.strip()) + "\\par" for l in note.splitlines() if l.strip()]
    out.append("\\clearpage")
    return "\n".join(out) + "\n"

def two_columns(items):
    cells = [re.sub(r"([\\`*_\[\]<>|.#])", r"\\\1", x) for x in items]
    cells += [""] * (len(cells) % 2)
    rule = "-" * 40   # long rule = two equal-width columns
    rows = [f"| {a} | {b} |" for a, b in zip(cells[::2], cells[1::2])]
    return ["", "|   |   |", f"|{rule}|{rule}|", *rows, ""]

def columns_for_lists(out):
    """Two or more short numbered entries in a row go into two columns."""
    result, run, raw = [], [], []
    for line in out + [None]:
        parts = re.split(r"\s+(?=\d+\. )", line) if line else []
        if parts and all(re.match(r"\d+\. .{1,35}$", p) for p in parts):
            run += parts
            raw.append(line)
        elif line == "" and run:
            raw.append(line)
        else:
            result += two_columns(run) if len(run) >= 2 else raw
            run, raw = [], []
            if line is not None:
                result.append(line)
    return result

def to_markdown(lines, headings):
    out = []
    start = 0 if len(lines[0]) > 70 else 1   # a long first line is content
    for i, line in enumerate(lines[start:], start):
        line = line.replace("![", "!\\[")   # no images from pasted text
        if i in headings:
            out += ["", "# " + line, ""]
        elif 0 < len(line) <= 60 and not re.match(r"\d+\.", line) and heads_a_list(lines, i):
            bold = line.replace("*", "\\*")   # title of a list, not a chapter
            out += ["", f"**{bold}**", ""]
        else:
            out.append(line)
    return "\n".join(columns_for_lists(out)).strip() + "\n"

def build_pdf(md, title, author, publisher, fields, note):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        shutil.copytree(FONTS, d / "fonts")
        (d / "book.md").write_text(md, encoding="utf-8")
        (d / "before.tex").write_text(front_pages(fields, note), encoding="utf-8")
        (d / "names.tex").write_text(
            f"\\newcommand{{\\booktitle}}{{{tex(title)}}}\n"
            f"\\newcommand{{\\publisher}}{{{tex(publisher)}}}\n", encoding="utf-8")
        # Poems (mostly short lines): gap between verses, no indent
        body = [l for l in md.splitlines() if l and not l.startswith("#")]
        if body and sorted(map(len, body))[len(body) // 2] < 70:
            with (d / "names.tex").open("a", encoding="utf-8") as f:
                f.write("\\AtBeginDocument{\\setlength{\\parskip}{8pt}\\setlength{\\parindent}{0pt}}\n")
        cmd = ["pandoc", "book.md", "-o", "book.pdf",
               "-f", "markdown+hard_line_breaks-raw_tex-raw_attribute-tex_math_dollars",
               "--pdf-engine=xelatex", "--toc",
               "-H", "names.tex", "-H", str(LAYOUT),
               "-M", f"title={title}", "-M", f"author={author}", "-B", "before.tex",
               "-V", "documentclass=book", "-V", "classoption=openany",
               "-V", "indent=true", "-V", "geometry:a5paper", "-V", "geometry:margin=18mm",
               "-V", "mainfont=BalooThambi2-Regular.ttf",
               "-V", "mainfontoptions=Path=fonts/",
               "-V", "mainfontoptions=BoldFont=BalooThambi2-Bold.ttf",
               "-V", "mainfontoptions=Script=Tamil"]
        r = subprocess.run(cmd, cwd=d, capture_output=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError(r.stderr[-3000:])
        return (d / "book.pdf").read_bytes()

def add_cover(book, cover, name):
    if not name.lower().endswith(".pdf"):
        img = Image.open(io.BytesIO(cover)).convert("RGB")
        page = Image.new("RGB", (1748, 2480), "white")   # A5 at 300 dpi
        k = min(page.width / img.width, page.height / img.height)
        img = img.resize((int(img.width * k), int(img.height * k)))
        page.paste(img, ((page.width - img.width) // 2, (page.height - img.height) // 2))
        buf = io.BytesIO()
        page.save(buf, "PDF", resolution=300)
        cover = buf.getvalue()
    writer = PdfWriter()
    writer.add_page(PdfReader(io.BytesIO(cover)).pages[0])
    writer.append(PdfReader(io.BytesIO(book)))
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
