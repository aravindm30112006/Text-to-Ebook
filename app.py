import streamlit as st
from build import add_cover, build_pdf, read_doc, read_docx, to_markdown
from detect import parse

st.title("Text to Ebook")
upload = st.file_uploader("Upload a .txt or Word (.doc, .docx) file", type=["txt", "doc", "docx"])
if not upload:
    text = st.text_area("Or paste your text", height=250)
elif upload.name.lower().endswith(".docx"):
    text = read_docx(upload.getvalue())
elif upload.name.lower().endswith(".doc"):
    try:
        text = read_doc(upload.getvalue())
    except Exception as e:
        st.error(f"Could not read this .doc file: {e}")
        st.stop()
else:
    text = upload.getvalue().decode("utf-8-sig", errors="replace")

lines, title, author, short, likely = parse(text)
if not lines:
    st.stop()

key = str(hash(text))   # new text resets the boxes
title = st.text_input("மின்னூல் பெயர்", title, key="t" + key)
category = st.text_input("வகை")
author = st.text_input("ஆசிரியர் பெயர்", author, key="a" + key)
cover_by = st.text_input("அட்டைப்படம் (name of the cover designer)")
made_by = st.text_input("மின்னூலாக்கம்")
publisher = st.text_input("வெளியீடு", "அம்பேத்கர்.இன்")
email = st.text_input("மின்னஞ்சல் முகவரி", "ambedkar.in@gmail.com")
licence = st.text_area("மின்னூல் காப்புரிமை",
                       "Creative Commons Attribution-NonCommercial-ShareAlike (CC BY-NC-SA 4.0)")
note = st.text_area("புத்தக குறிப்பு (what the book is about)", height=150)
cover = st.file_uploader("Front cover (image or PDF)", type=["png", "jpg", "jpeg", "pdf"])
fields = [("மின்னூல் பெயர்", title), ("வகை", category), ("ஆசிரியர் பெயர்", author),
          ("அட்டைப்படம்", cover_by), ("மின்னூலாக்கம்", made_by), ("வெளியீடு", publisher),
          ("மின்னஞ்சல் முகவரி", email), ("மின்னூல் காப்புரிமை", licence)]
headings = st.multiselect(
    "Chapter headings (remove wrong ones, add missed ones)",
    short, default=likely, format_func=lambda i: f"{i + 1}: {lines[i]}", key="h" + key)

if st.button("Create book", type="primary"):
    md = to_markdown(lines, set(headings))
    try:
        with st.spinner("Making your PDF..."):
            pdf = build_pdf(md, title, author, publisher, fields, note)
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