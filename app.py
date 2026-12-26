import streamlit as st
from build import add_cover, build_pdf, to_markdown
from detect import parse

st.title("Text to Ebook")
upload = st.file_uploader("Upload a .txt file", type="txt")
if upload:
    text = upload.getvalue().decode("utf-8-sig", errors="replace")
else:
    text = st.text_area("Or paste your text", height=250)

lines, title, author, short, likely = parse(text)
if not lines:
    st.stop()

key = str(hash(text))   # new text resets the boxes
title = st.text_input("Book title", title, key="t" + key)
author = st.text_input("Author", author, key="a" + key)
publisher = st.text_input("Publisher name")
cover = st.file_uploader("Cover page (image or PDF)", type=["png", "jpg", "jpeg", "pdf"])
headings = st.multiselect(
    "Chapter headings (remove wrong ones, add missed ones)",
    short, default=likely, format_func=lambda i: f"{i + 1}: {lines[i]}", key="h" + key)

if st.button("Create book", type="primary"):
    md = to_markdown(lines, set(headings))
    try:
        with st.spinner("Making your PDF..."):
            pdf = build_pdf(md, title, author, publisher)
            if cover:
                pdf = add_cover(pdf, cover.getvalue(), cover.name)
        st.session_state.book = (key, md, pdf)
    except Exception as e:
        st.error("The build failed.")
        st.code(str(e))

if st.session_state.get("book", ("",))[0] == key:
    _, md, pdf = st.session_state.book
    st.success("Your book is ready.")
    st.download_button("Download PDF", pdf, "book.pdf", "application/pdf")
    st.download_button("Download .md", md.encode("utf-8"), "book.md", "text/markdown")