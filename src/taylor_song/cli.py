from __future__ import annotations

import argparse

from .core import build_database, search


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Find Taylor Swift lyric lines semantically close to a phrase."
    )
    subparsers = parser.add_subparsers(dest="command")

    build_parser = subparsers.add_parser("build", help="Build/rebuild the local DuckDB index")
    build_parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only index the first N lyric lines; useful for smoke tests.",
    )
    build_parser.set_defaults(command="build")

    search_parser = subparsers.add_parser("search", help="Search for matching lyric lines")
    search_parser.add_argument("query", help="Phrase to search for")
    search_parser.add_argument("-k", "--top-k", type=int, default=5, help="Number of matches")
    search_parser.set_defaults(command="search")

    args = parser.parse_args()

    if args.command == "build":
        n_lines = build_database(limit=args.limit)
        print(f"Built lyric index with {n_lines:,} lines.")
        return

    if args.command == "search":
        results = search(args.query, args.top_k)
        for row in results.itertuples():
            print(f"{row.score:.3f}  {row.lyric}")
            print(f"       — {row.song} / {row.album}")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
