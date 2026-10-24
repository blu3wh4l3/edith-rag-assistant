"""
Entry point for the personal cybersecurity research assistant.
Run this file directly to execute the pipeline steps.
"""

from src.ingest.loader import ingest
from src.ingest.metadata_store import init_db
from src.embed.indexer import build_index
from src.search.query import semantic_search
import argparse


def cmd_init(args):
    init_db()
    print("Database initialized.")


def cmd_ingest(args):
    ingest()
    print("Ingested local markdown file.")


def cmd_index(args):
    build_index()
    print("Embedded all the chunks.")


def cmd_search(args):
    reranked_results = semantic_search(args.query, args.vuln_type)
    print(f"Search Result: \n{reranked_results}")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="edith.py",
        usage="python3 edith.py <COMMAND> <OPTIOS>",
        description="EDITH - AI powered Cybersecurity reseearch assistant",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Init
    init_parser = subparsers.add_parser("init", help="Initialize the metadata database")
    init_parser.set_defaults(handler=cmd_init)

    # Ingest
    ingest_parser = subparsers.add_parser(
        "ingest", help="Register local markdown files from data/raw/"
    )
    ingest_parser.set_defaults(handler=cmd_ingest)

    # Index
    index_parser = subparsers.add_parser(
        "index", help="Chunk and embed resources into chromadb"
    )
    index_parser.set_defaults(handler=cmd_index)

    # Search
    search_parser = subparsers.add_parser(
        "search", help="Takes query from user and finds semantically similar contents"
    )
    search_parser.set_defaults(handler=cmd_search)
    search_parser.add_argument("query")
    search_parser.add_argument("--top-k", dest="top_k", type=int)
    search_parser.add_argument("--vuln-type", dest="vuln_type")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
