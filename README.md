# Text-to-Ebook

A Streamlit web app that converts plain Tamil or English text into an A5 ebook PDF using Pandoc and XeLaTeX.

## Features

- **Text input**: Upload a `.txt` file or paste plain text directly.
- **Metadata & heading detection**: Parses `Title - Author` from the first line and suggests likely chapter headings for review in the UI.
- **Optional cover page**: Accepts a PNG, JPG, JPEG, or PDF cover and prepends it to the generated book.
- **Typesetting**: Formats an A5 book with running headers, a table of contents (`பொருளடக்கம்`), Tamil line-breaking support, and automatic verse spacing for short-line poems.
- **Exports**: Download both the final `book.pdf` and intermediate `book.md`.

## Local Setup

### Prerequisites

- Python 3
- [Pandoc](https://pandoc.org/)
- XeLaTeX (e.g. MiKTeX on Windows, or TeX Live on Linux/macOS)

### Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

By default, `build.py` uses `Nirmala UI` on Windows and `FreeSerif` on other platforms. You can override this with the `BOOK_FONT` environment variable:

```bash
BOOK_FONT="Noto Sans Tamil" streamlit run app.py
```

## Deploying on Streamlit Community Cloud

This repository includes:

- `requirements.txt` for Python dependencies (`streamlit`, `pypdf`, `Pillow`)
- `packages.txt` for Linux system packages (`pandoc`, `texlive-xetex`, `texlive-latex-extra`, `lmodern`, `fonts-freefont-ttf`)

Deploy directly from GitHub with `app.py` as the main file.

## Project Files

- `app.py` — Streamlit UI and download workflow
- `detect.py` — Title, author, and chapter heading candidate detection
- `build.py` — Markdown conversion, sandboxed Pandoc/XeLaTeX PDF build, and cover merging
- `layout.tex` — XeLaTeX page layout, Tamil typography, and header configuration
