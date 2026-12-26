import io, os, platform, subprocess, tempfile
from pathlib import Path
from PIL import Image
from pypdf import PdfReader, PdfWriter

LAYOUT = Path(__file__).with_name("layout.tex")
FONT = os.environ.get("BOOK_FONT", "Nirmala UI" if platform.system() == "Windows" else "FreeSerif")

def tex(s):
    special = {"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(special.get(c, "\\" + c if c in "&%$#_{}" else c) for c in s)

def to_markdown(lines, headings):
    out = []
    for i, line in enumerate(lines[1:], 1):
        out += ["", "# " + line, ""] if i in headings else [line]
    return "\n".join(out).strip() + "\n"

def build_pdf(md, title, author, publisher):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "book.md").write_text(md, encoding="utf-8")
        (d / "names.tex").write_text(
            f"\\newcommand{{\\booktitle}}{{{tex(title)}}}\n"
            f"\\newcommand{{\\publisher}}{{{tex(publisher)}}}\n", encoding="utf-8")
        # Poems (mostly short lines): gap between verses, no indent
        body = [l for l in md.splitlines() if l and not l.startswith("#")]
        if body and sorted(map(len, body))[len(body) // 2] < 70:
            with (d / "names.tex").open("a", encoding="utf-8") as f:
                f.write("\\AtBeginDocument{\\setlength{\\parskip}{8pt}\\setlength{\\parindent}{0pt}}\n")
        (d / "no_images.lua").write_text("function Image(el) return el.caption end\n", encoding="utf-8")
        cmd = ["pandoc", "book.md", "-o", "book.pdf",
               "-f", "markdown+hard_line_breaks-raw_tex-raw_attribute-tex_math_dollars",
               "--sandbox", "--lua-filter=no_images.lua",
               "--pdf-engine=xelatex", "--toc",
               "-H", "names.tex", "-H", str(LAYOUT),
               "-M", f"title={title}", "-M", f"author={author}", "-M", f"date={publisher}",
               "-V", "documentclass=book", "-V", "classoption=openany",
               "-V", "indent=true", "-V", "geometry:a5paper", "-V", "geometry:margin=18mm",
               "-V", f"mainfont={FONT}", "-V", "mainfontoptions=Script=Tamil"]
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