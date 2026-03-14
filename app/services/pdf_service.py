import fitz


def extract_metadata(file):

    pdf = fitz.open(stream=file.file.read(), filetype="pdf")

    metadata = pdf.metadata

    title = metadata.get("title")
    author = metadata.get("author")

    page_count = pdf.page_count

    text = ""

    # scan pages until we get enough text
    for page in pdf:
        page_text = page.get_text().strip()

        if page_text:
            text += " " + page_text

        if len(text) >= 300:
            break

    excerpt = text[:300]

    return {
        "title": title,
        "author": author,
        "page_count": page_count,
        "excerpt": excerpt
    }