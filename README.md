# There is a Taylor Swift song about that

Tiny local MVP for the meme: give it a sentence, and it finds Taylor Swift lyric lines that are semantically close to it.

It is intentionally boring tech:

- DuckDB for storage and vector search
- marimo as the runnable notebook/app
- `sentence-transformers/all-MiniLM-L6-v2` for small CPU-friendly embeddings
- no server, no Docker, no cloud calls after the model and dataset are downloaded

## Legal note

Taylor Swift lyrics are copyrighted by their respective publishers and rights holders.

This repo does **not** include lyric data. The notebook clones a public dataset locally into `data/`, which is ignored by git.

Use this for personal/local experimentation only. Do not redistribute the lyric corpus, generated database, or substantial lyric excerpts. If you want to publish or host something based on this, get the proper licenses from the publishers/rights holders first.

## Setup

Install `uv` if you do not already have it:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Clone this repo:

```bash
git clone git@github.com:agbocsardi/there-is-a-taylor-swift-song-about-that.git
cd there-is-a-taylor-swift-song-about-that
```

Run the marimo app:

```bash
uv run marimo run app.py
```

Or open it interactively:

```bash
uv run marimo edit app.py
```

The first run will:

1. Clone the lyrics dataset into `data/Taylor-Swift-Lyrics/`
2. Parse lyric `.txt` files into individual lyric lines
3. Download the small embedding model
4. Build `taylor_swift.duckdb`
5. Search for matching lines

Subsequent runs reuse the local dataset and DuckDB database.

## Usage

Edit the `query` and `top_k` controls in the marimo app.

The output shows:

- similarity score
- lyric line
- song
- album
- source file path

## Notes

The lyric dataset source is currently:

- <https://github.com/ishijo/Taylor-Swift-Lyrics>

That dataset was collected from Genius. This repo treats it as an external local input, not as redistributable project data.

The app keeps cleaning deliberately simple. It skips obvious Genius boilerplate, section headings like `[Chorus]`, empty lines, and very short lines. It is good enough for a meme MVP, not a canonical lyrics parser.
