import re
import chromadb
from sentence_transformers import SentenceTransformer
from pathlib import Path
import frontmatter

RAW_DIR = Path("data/raw/")
EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
CHROMADB_PATH = Path("data/db/chroma")
COLLECTION_NAME = "cybersec_kb"


def split_into_section(markdown_text: str) -> list[str]:
    """Split markdown into raw header+body sections, respecting fenced code blocks."""
    sections = []
    current_section = []
    inside_code_block: bool = False
    for line in markdown_text.splitlines(keepends=True):

        # check if the current line is a codeblock
        if line.strip().startswith("```"):
            inside_code_block = not inside_code_block
            current_section.append(line)
            continue

        # Check if this line is a new section header
        if not inside_code_block and re.match(r"(^#{1,3}\s+)", line):
            inside_code_block = False
            # check if there was a previous section saved in current_section
            # if present, save it in the sections list
            if current_section:
                sections.append("".join(current_section))
            current_section = [line]
            continue

        ## For normal section content which is not a header or a code block
        current_section.append(line)

    if current_section:
        sections.append("".join(current_section))
    return sections


def parse_section(section_text: str) -> tuple[int, str, str]:
    """Split a raw section into (header_level, header_title, body_text).
    body_text excludes the header line itself — needed so an empty-body
    parent section can actually be detected as empty."""

    lines = section_text.splitlines(keepends=True)
    header_match = re.match(r"^(#{1,3})\s+(.*)", lines[0]) if lines else None

    if header_match:
        header_level = len(header_match.group(1))
        header_title = header_match.group(2)
        body = "".join(lines[1:])

    else:
        header_level = 0
        header_title = "General"
        body = section_text

    return header_level, header_title, body


def build_breadcrumb(header_stack):
    """Combine the current header stack (top-level to deepest) into a breadcrumb string."""
    return " > ".join(header for header in header_stack if header)


def make_prefix(title: str, breadcrumb: str) -> str:
    """Prepare prefix to be added before each chunk for better contextual awareness"""
    return f"{title} - {breadcrumb}\n" if breadcrumb else f"{title}\n"


def split_into_subchunks(body_text, max_words, overlap):
    sub_chunks = []
    words = body_text.split()
    if len(words) < max_words:
        return [body_text]

    else:
        i = 0
        while i < len(words):
            sub_chunk = " ".join(words[i : i + max_words])
            sub_chunks.append(sub_chunk)
            i = i + (max_words - overlap)
    return sub_chunks


def flush_chunk(
    title: str, breadcrumb: str, body_text: str, max_words: int, overlap: int
):
    """Turn a section's body text into (chunk_text, breadcrumb) pairs.
    Returns an empty list if the body has no real content — i.e. a parent
    header with only child subsections and no text of its own."""

    if not body_text.strip():
        return []
    prefix = make_prefix(title, breadcrumb)
    return [
        (prefix + subchunk, breadcrumb)
        for subchunk in split_into_subchunks(body_text, max_words, overlap)
    ]


def chunk_with_hierarchy(markdown_text: str, title, max_words=160, overlap=23):
    chunks = []
    sections = split_into_section(markdown_text)
    header_stack = [None, None, None]
    for section in sections:

        # Call parse_section method and pass each section to get heading level, title and the body content
        level, header_title, body_text = parse_section(section)

        if level > 0:
            header_stack[level - 1] = header_title

            for i in range(level, 3):
                header_stack[i] = None

        header_breadcrumb = build_breadcrumb(header_stack)
        chunks.extend(
            flush_chunk(title, header_breadcrumb, body_text, max_words, overlap)
        )
    return chunks


def build_index():
    print("Loading embedding model...")
    model = SentenceTransformer(EMBED_MODEL_NAME)

    print("Connecting to ChromaDB...")
    client = chromadb.HttpClient(host="localhost", port=8000)
    collection = client.get_or_create_collection(COLLECTION_NAME)

    for md_file in RAW_DIR.rglob("*.md"):
        post = frontmatter.load(md_file)
        chunk_pairs = chunk_with_hierarchy(post.content, post.get("title"))
        texts = [chunk[0] for chunk in chunk_pairs]
        sections = [chunk[1] for chunk in chunk_pairs]
        ids = [
            f"{post.get("source") or "unknown"}-{post.get("title") or md_file.stem}-{i}"
            for i in range(len(texts))
        ]
        embeddings = model.encode(texts, show_progress_bar=True).tolist()
        metadatas = [
            {
                "title": post.get("title", md_file.stem),
                "source": post.get("source", "unknown"),
                "url": post.get("url", ""),
                "vuln_type": post.get("vuln_type", ""),
                "severity": post.get("severity", ""),
                "content_type": post.get("content_type", "reference"),
                "technology": post.get("technology", "general"),
                "cwe_id": post.get("cwe_id", "NA"),
                "tags": ",".join(post.get("tags", [])),
                "filepath": str(md_file),
                "section": sections[i],
                "chunk_index": i,
            }
            for i in range(len(texts))
        ]

        # Remove old entries for this file first, so re-running is safe
        # if the file's content or chunk count changed
        existing_records = collection.get(where={"filepath": str(md_file)})
        if existing_records and existing_records.get("ids"):
            collection.delete(ids=existing_records["ids"])

        collection.add(
            ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas
        )
        print(
            f"Indexed {len(texts)} chunks from: {post.get("title", md_file.stem)}, source: {post.get('source') or 'unknown'}"
        )
    print("Indexing complete.")


if __name__ == "__main__":
    build_index()
