# Personal AI Cybersecurity Research Assistant — Build Roadmap

A quick note before you start: this plan uses well-established, real, widely-documented
libraries (ChromaDB, sentence-transformers, FastAPI, etc.). Exact version numbers and some
method signatures change over time, so **check PyPI / official docs for the current version
before pinning versions in production**, especially for ChromaDB, which has changed its API
across major versions in the past. I'll flag those spots below.

---

## 0. High-level architecture

```
raw sources (OWASP docs, PortSwigger, blogs, CVEs, your notes)
        │
        ▼
[Stage 1] Ingestion & metadata store  →  local files + SQLite/JSON metadata
        │
        ▼
[Stage 2] Chunking + Embeddings  →  ChromaDB (vector store)
        │
        ▼
[Stage 3] RAG layer  →  LLM (local via Ollama, or API via Anthropic/OpenAI)
        │
        ▼
[Stage 4-7] Automated ingestion, personal notes import, scenario reasoning,
            conversation memory, feedback loop
```

Recommended language/stack: **Python 3.11+**, since every library you need (embeddings,
vector DB, RAG orchestration, web scraping) has first-class Python support. I'm confident
Python is the right choice here — this isn't a guess, it's the dominant ecosystem for this
kind of project.

I am not 100% certain what OS/hardware you're on, so the setup commands below assume
Linux/macOS with a terminal. If you're on Windows, use WSL2 — I'd recommend verifying WSL2
setup steps from Microsoft's current docs since that process does change over time.

---

## 1. Environment setup (do this first, in order)

```bash
# 1. Create project folder
mkdir cybersec-rag-assistant && cd cybersec-rag-assistant

# 2. Create a virtual environment
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 3. Upgrade pip
pip install --upgrade pip

# 4. Initialize git (recommended, not optional if you'll grow this over months)
git init
```

### Core dependencies — install in this order

```bash
# Stage 1: knowledge base + metadata
pip install python-frontmatter pyyaml beautifulsoup4 requests markdownify

# Stage 2: embeddings + vector search
pip install sentence-transformers chromadb

# Stage 3: RAG / LLM orchestration (pick based on whether you want local or API-based LLM)
pip install anthropic          # if using Claude via API
# OR
pip install ollama             # if you want a fully local LLM

# Stage 4: automated web ingestion
pip install trafilatura newspaper3k playwright

# Stage 5+: notes import
pip install python-frontmatter  # already installed above, used again for Obsidian notes

# General utilities
pip install tqdm python-dotenv
```

I'm confident these packages exist and are the standard choices (they're widely used,
actively maintained libraries), but I have **not verified their exact current version
numbers** — run `pip index versions <package>` or check PyPI before you pin versions in a
`requirements.txt`, since APIs (especially ChromaDB's client initialization syntax) have
changed across major releases.

Freeze your environment once it works:
```bash
pip freeze > requirements.txt
```

---

## 2. Project structure

```
cybersec-rag-assistant/
├── data/
│   ├── raw/              # original scraped/saved articles (markdown or html)
│   ├── notes/            # your own Obsidian/CTF/VAPT notes
│   └── db/                # chroma persistent storage
├── src/
│   ├── ingest/
│   │   ├── loader.py       # reads local markdown/text files
│   │   ├── web_ingest.py   # Stage 4: URL -> cleaned article
│   │   └── metadata.py     # SQLite metadata store
│   ├── embed/
│   │   └── indexer.py      # chunk + embed + push to ChromaDB
│   ├── search/
│   │   └── query.py        # semantic search interface
│   ├── rag/
│   │   └── assistant.py    # Stage 3: retrieval + LLM answer + citations
│   └── cli.py               # simple command-line entry point
├── requirements.txt
└── README.md
```

---

## Stage 1 — Knowledge Base (start here)

**Goal:** get a folder of markdown/text resources with structured metadata (source, title,
URL, tags, date added) that you can later embed.

### Universal Markdown file template

```
---
title: "VULN TITLE"
source: "SOURCE PLATFORM"
url: "SOURCE URL"
tags: [COMMA SEPARATED LIST OF TAGS FOR THE VULN]
vuln_type: "TYPE OF VULNERABILITY"
severity: "SEVERITY OF THE VULNERABILITY"
technology: "SPECIFIC TECHNOLOGY IMPACTED BY THE VULNERABILITY OR GENERIC"
content_type: "TYPE OF THE CONTENT LIKE REFERENCE, WRITEUP, CVE, NOTES ETC"
related_vulns: [COMMA SEPARATED VULNERABILITIES RELATED TO THIS]
---

Definition
Impact
Root Cause
Attack Vectors
Exploitation
Bypass Techniques
Testing Methodolgy
Prevention







```

### `src/ingest/metadata.py`

```python
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("data/db/metadata.sqlite3")

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS resources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            source TEXT,
            url TEXT,
            filepath TEXT NOT NULL UNIQUE,
            tags TEXT,
            added_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def add_resource(title, source, url, filepath, tags=""):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR IGNORE INTO resources (title, source, url, filepath, tags, added_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (title, source, url, filepath, tags, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print(f"Initialized metadata DB at {DB_PATH}")
```

### `src/ingest/loader.py`

Reads markdown files with YAML frontmatter (title, source, tags) — a simple convention so
every resource you drop into `data/raw/` is self-describing.

```python
import frontmatter
from pathlib import Path
from .metadata import add_resource, init_db

RAW_DIR = Path("data/raw")

def ingest_folder():
    init_db()
    for md_file in RAW_DIR.rglob("*.md"):
        post = frontmatter.load(md_file)
        title = post.get("title", md_file.stem)
        source = post.get("source", "unknown")
        url = post.get("url", "")
        tags = ",".join(post.get("tags", []))
        add_resource(title, source, url, str(md_file), tags)
        print(f"Ingested: {title}")

if __name__ == "__main__":
    ingest_folder()
```

### Example resource file: `data/raw/owasp/sql-injection.md`

```markdown
---
title: "SQL Injection"
source: "OWASP"
url: "https://owasp.org/www-community/attacks/SQL_Injection"
tags: [sql-injection, web, owasp]
---

SQL Injection occurs when untrusted input is concatenated into a SQL query...
(your notes/summary here)
```

Run it:
```bash
mkdir -p data/raw/owasp
# create the file above manually
python -m src.ingest.loader
```

This gives you Stage 1 fully working: a structured, queryable metadata store over a folder
of markdown resources. Don't move to Stage 2 until you're comfortable adding resources this
way — it's the foundation everything else builds on.

---

## Stage 2 — Semantic Search (embeddings + ChromaDB)

**Goal:** chunk each document, embed the chunks, store them in ChromaDB, and query by
meaning instead of keyword.

### `src/embed/indexer.py`

```python
import chromadb
from sentence_transformers import SentenceTransformer
from pathlib import Path
import frontmatter

MODEL_NAME = "all-MiniLM-L6-v2"   # small, fast, good baseline — verify current
                                    # recommended models on the sentence-transformers docs
CHROMA_PATH = "data/db/chroma"
COLLECTION_NAME = "security_kb"

def chunk_text(text, chunk_size=500, overlap=50):
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks

def build_index():
    model = SentenceTransformer(MODEL_NAME)
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(COLLECTION_NAME)

    for md_file in Path("data/raw").rglob("*.md"):
        post = frontmatter.load(md_file)
        chunks = chunk_text(post.content)
        embeddings = model.encode(chunks).tolist()
        ids = [f"{md_file.stem}-{i}" for i in range(len(chunks))]
        metadatas = [{
            "title": post.get("title", md_file.stem),
            "source": post.get("source", "unknown"),
            "url": post.get("url", ""),
            "filepath": str(md_file),
        } for _ in chunks]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )
        print(f"Indexed {len(chunks)} chunks from {md_file.name}")

if __name__ == "__main__":
    build_index()
```

I'm fairly confident in `PersistentClient`, `get_or_create_collection`, and
`collection.add(...)` as the current ChromaDB API shape, since these are the
long-standing basic operations — but I have **not verified this against the latest
ChromaDB release**, and this library's API has had breaking changes across major
versions before. Check `chromadb`'s current docs/changelog before relying on this in
production.

### `src/search/query.py`

```python
import chromadb
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
CHROMA_PATH = "data/db/chroma"
COLLECTION_NAME = "security_kb"

def semantic_search(query, top_k=5):
    model = SentenceTransformer(MODEL_NAME)
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(COLLECTION_NAME)

    query_embedding = model.encode([query]).tolist()
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k
    )

    for doc, meta, dist in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        print(f"\n[{meta['title']}] (source: {meta['source']}, score: {dist:.3f})")
        print(doc[:300], "...")

if __name__ == "__main__":
    q = input("Search query: ")
    semantic_search(q)
```

Run:
```bash
python -m src.embed.indexer   # build the index once, or whenever you add resources
python -m src.search.query    # try a natural-language query
```

---

## Stage 3 — RAG Assistant (outline, build after 1 & 2 are solid)

**Goal:** feed the top retrieved chunks + the user's question into an LLM, get back an
explanation grounded in those sources with citations.

Two real options, pick one:
- **API-based**: use the `anthropic` Python SDK to call a Claude model. You'll need an
  Anthropic API key. I'm not going to guess the exact current model string or pricing —
  check `https://docs.claude.com` for current model names before hardcoding one.
- **Fully local**: run a model via Ollama (e.g. Llama or Mistral variants) so nothing
  leaves your machine — useful if your notes contain sensitive client VAPT data. Check
  Ollama's current docs for the current install and model-pull commands.

Rough shape of the assistant function (illustrative — verify exact SDK method names
against current docs before running):

```python
# src/rag/assistant.py  (skeleton — verify SDK call syntax against current docs)
from src.search.query import semantic_search  # adapt to return structured results, not print

def answer_question(question):
    results = semantic_search(question, top_k=5)  # adapt to return data, not print
    context = "\n\n".join(f"[{r['title']}]: {r['text']}" for r in results)

    prompt = f"""You are a cybersecurity research assistant. Using ONLY the context
below, explain the relevant vulnerability/behavior and suggest what to investigate next.
Cite sources by title.

Context:
{context}

Question: {question}
"""
    # call your chosen LLM here (anthropic client or ollama) and return the response
```

I deliberately left the LLM call itself out rather than inventing exact method names —
please pull the current call syntax from whichever SDK's docs you choose
(`docs.claude.com` for Anthropic, or Ollama's GitHub README for local).

---

## Stages 4–7 (build after 1–3 work end-to-end)

I'll keep this section as a roadmap rather than full code, since building these before
your core RAG loop works would be premature:

- **Stage 4 (Automated ingestion):** use `trafilatura` or `newspaper3k` to pull clean
  article text from a URL, then run it through the same chunk/embed pipeline from Stage 2.
- **Stage 5 (Personal KB):** Obsidian notes are just markdown files with frontmatter —
  your Stage 1 loader already handles this format; point it at your Obsidian vault folder.
- **Stage 6 (Scenario understanding):** this is really Stage 3's prompt engineering taken
  further — you feed in a testing scenario description instead of a direct question, and
  ask the LLM to identify likely vulnerability classes before retrieving.
- **Stage 7 (Advanced assistant):** conversation history is just accumulating prior
  turns into the prompt/context; feedback/rating means storing a thumbs up/down per
  answer in your SQLite metadata store so you can later filter or fine-tune retrieval.

---

## Suggested order of work (practical checklist)

1. Get Stage 1 running with ~10 real resources you manually format.
2. Get Stage 2 running, confirm semantic search actually returns relevant chunks for a
   few test queries you know the answer to.
3. Wire up Stage 3 with a single LLM call, no fancy prompting yet — just retrieve + ask.
4. Only then automate ingestion (Stage 4) so you can scale past manually-formatted files.
5. Import your real notes (Stage 5).
6. Iterate on prompting for scenario-based reasoning (Stage 6).
7. Add memory/feedback last (Stage 7) — it's the most complex and least foundational.

---

### A general caution
This tool is squarely a defensive/research aid (organizing public security knowledge and
your own notes for faster lookup) — that's a legitimate and common use case. If later
stages start generating exploit code or attack payloads rather than explaining concepts
and pointing to resources, keep that generation scoped to authorized testing you're
actually engaged to do.



# Code block checking

```python

sections = []
current_section = []
inside_code_block = False

for line in markdown_text.splitlines(keepends=True):

    # Check for code fence
    if line.strip().startswith("```"):
        inside_code_block = not inside_code_block
        current_section.append(line)
        continue

    # Check for a Markdown header, but ONLY outside code blocks
    if not inside_code_block and re.match(r'^#{1,3}\s+', line):
        # Save the previous section
        if current_section:
            sections.append(''.join(current_section))

        # Start the new section, including its header
        current_section = [line]
        continue

    # Normal content
    current_section.append(line)

# Don't forget the last section
if current_section:
    sections.append(''.join(current_section))

```

# Chunking with section header heirarchy

```python
def split_into_sections(markdown_text: str) -> list[str]:
    """Split markdown into raw header+body sections, respecting fenced code blocks."""
    sections = []
    current_section = []
    inside_code_block = False

    for line in markdown_text.splitlines(keepends=True):
        if line.strip().startswith("```"):
            inside_code_block = not inside_code_block
            current_section.append(line)
            continue

        if not inside_code_block and re.match(r'(^#{1,3}\s+)', line):
            if current_section:
                sections.append("".join(current_section))
            current_section = [line]
            continue

        current_section.append(line)

    if current_section:
        sections.append("".join(current_section))

    return sections


def parse_section(section_text: str) -> tuple[int, str, str]:
    """Split a raw section into (header_level, header_title, body_text).
    body_text excludes the header line itself — needed so an empty-body
    parent section can actually be detected as empty."""
    lines = section_text.splitlines(keepends=True)
    header_match = re.match(r'^(#{1,3})\s+(.*)', lines[0]) if lines else None

    if header_match:
        level = len(header_match.group(1))
        title = header_match.group(2).strip()
        body = "".join(lines[1:])
    else:
        level = 0
        title = "General"
        body = section_text

    return level, title, body


def build_breadcrumb(header_stack: list[str]) -> str:
    """Combine the current header stack (top-level to deepest) into a breadcrumb string."""
    return " > ".join(h for h in header_stack if h)


def make_prefix(title: str, breadcrumb: str) -> str:
    return f"{title} - {breadcrumb}\n\n" if breadcrumb else f"{title}\n\n"


def split_into_subchunks(body_text: str, max_words: int, overlap: int) -> list[str]:
    """Split body text into overlapping word-count chunks. Assumes body_text is non-empty."""
    words = body_text.split()
    if len(words) < max_words:
        return [body_text]

    subchunks = []
    i = 0
    while i < len(words):
        subchunks.append(" ".join(words[i:i + max_words]))
        i += (max_words - overlap)
    return subchunks


def flush_chunk(body_text: str, title: str, breadcrumb: str, max_words: int, overlap: int) -> list[tuple[str, str]]:
    """Turn a section's body text into (chunk_text, breadcrumb) pairs.
    Returns an empty list if the body has no real content — i.e. a parent
    header with only child subsections and no text of its own."""
    if not body_text.strip():
        return []

    prefix = make_prefix(title, breadcrumb)
    return [(prefix + piece, breadcrumb) for piece in split_into_subchunks(body_text, max_words, overlap)]


def chunk_with_hierarchy(markdown_text: str, title: str, max_words: int = 200, overlap: int = 23) -> list[tuple[str, str]]:
    """Walk the document's sections maintaining h1/h2/h3 state, producing
    breadcrumb-prefixed chunks. Skips sections with no body content of their own."""
    chunks = []
    header_stack = [None, None, None]  # index 0 = h1, 1 = h2, 2 = h3

    for section_text in split_into_sections(markdown_text):
        level, header_title, body_text = parse_section(section_text)

        if level > 0:
            header_stack[level - 1] = header_title
            for i in range(level, 3):
                header_stack[i] = None

        breadcrumb = build_breadcrumb(header_stack)
        chunks.extend(flush_chunk(body_text, title, breadcrumb, max_words, overlap))

    return chunks

```


# Keeping the correct index of the cross encoder results to fetch metadata after sorting
```python

@router.post("/search", response_model=SearchResponse)
def search(request: SearchRequest):
    results, reranked_results = semantic_search(request.query, request.vuln_type)

    indexed_scores = list(enumerate(reranked_results))
    sorted_by_score = sorted(indexed_scores, key=lambda pair: pair[1][1], reverse=True)

    final_results = [
        {**results[original_index], "score": score}
        for original_index, (_, score) in sorted_by_score
    ]

    return {"results": final_results}

```