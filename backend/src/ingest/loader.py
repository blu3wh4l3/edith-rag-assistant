from .metadata_store import add_resource, init_db
from pathlib import Path
import frontmatter

RAW_DIR = Path("data/raw/")


def ingest():

    init_db()
    for md_file in RAW_DIR.rglob("*.md"):
        post = frontmatter.load(md_file)
        add_resource(
            title=post.get("title", md_file.stem),
            source=post.get("source", "unknown"),
            url=post.get("url", ""),
            file_path=str(md_file),
            tags=",".join(post.get("tags", [])),
            vuln_type=post.get("vuln_type", ""),
            severity=post.get("severity", ""),
            content_type=post.get("content_type", "reference"),
            technology=post.get("technology", "general"),
            cwe_id=post.get("cwe_id", ""),
        )
        print(f"Ingested: {post.get("title")}")
