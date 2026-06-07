# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "duckdb>=1.1.0",
#   "marimo>=0.10.0",
#   "pandas>=2.2.0",
#   "sentence-transformers>=3.0.0",
# ]
# ///

import marimo

__generated_with = "0.10.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import re
    import subprocess
    from pathlib import Path

    import duckdb
    import marimo as mo
    import pandas as pd
    from sentence_transformers import SentenceTransformer
    return Path, SentenceTransformer, duckdb, mo, pd, re, subprocess


@app.cell
def _(Path):
    repo_root = Path(__file__).parent
    data_dir = repo_root / "data" / "Taylor-Swift-Lyrics"
    db_path = repo_root / "taylor_swift.duckdb"
    dataset_url = "https://github.com/ishijo/Taylor-Swift-Lyrics.git"
    model_name = "sentence-transformers/all-MiniLM-L6-v2"
    return data_dir, dataset_url, db_path, model_name, repo_root


@app.cell
def _(mo):
    mo.md(
        """
        # There is a Taylor Swift song about that

        Local meme search: embed Taylor Swift lyric lines, embed your phrase, then use DuckDB vector search to find nearby lyrics.

        The lyrics are copyrighted. This app downloads the dataset locally into `data/`, which is ignored by git. Don't redistribute the dataset or generated database.
        """
    )
    return


@app.cell
def _(data_dir, dataset_url, subprocess):
    if not data_dir.exists():
        data_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "--depth", "1", dataset_url, str(data_dir)],
            check=True,
        )
    data_dir
    return


@app.cell
def _(Path, data_dir, re):
    boilerplate_patterns = [
        r"^\d+\s+Contributors",
        r"^Translations",
        r"^See Taylor Swift Live",
        r"^Get tickets as low as",
        r"^You might also like",
        r"^Embed$",
        r"^\d+$",
    ]

    def clean_line(raw_line: str) -> str | None:
        line = raw_line.strip()
        if not line:
            return None
        if line.startswith("[") and line.endswith("]"):
            return None
        if any(re.search(pattern, line) for pattern in boilerplate_patterns):
            return None
        line = re.sub(r"\s+", " ", line)
        line = re.sub(r"^.*?Lyrics", "", line).strip() if "Lyrics" in line[:160] else line
        if len(line) < 12:
            return None
        return line

    def nicer_name(path_stem: str) -> str:
        name = re.sub(r"_+", " ", path_stem).strip()
        return name or path_stem

    def load_lyric_lines(data_dir: Path):
        rows = []
        albums_dir = data_dir / "data" / "Albums"
        for txt_path in sorted(albums_dir.glob("*/*.txt")):
            album = nicer_name(txt_path.parent.name)
            song = nicer_name(txt_path.stem)
            try:
                text = txt_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = txt_path.read_text(encoding="latin-1")

            seen_in_song = set()
            for line_no, raw_line in enumerate(text.splitlines(), start=1):
                line = clean_line(raw_line)
                if not line or line in seen_in_song:
                    continue
                seen_in_song.add(line)
                rows.append(
                    {
                        "album": album,
                        "song": song,
                        "line_no": line_no,
                        "lyric": line,
                        "source_path": str(txt_path.relative_to(data_dir)),
                    }
                )
        return rows

    return clean_line, load_lyric_lines, nicer_name


@app.cell
def _(SentenceTransformer, duckdb, load_lyric_lines, model_name, pd):
    def build_database(data_dir, db_path):
        rows = load_lyric_lines(data_dir)
        if not rows:
            raise RuntimeError("No lyric lines found. Check the dataset layout.")

        model = SentenceTransformer(model_name)
        lyrics = [row["lyric"] for row in rows]
        embeddings = model.encode(
            lyrics,
            batch_size=64,
            show_progress_bar=True,
            normalize_embeddings=True,
        ).tolist()

        df = pd.DataFrame(rows)
        df["embedding"] = embeddings

        con = duckdb.connect(str(db_path))
        con.install_extension("vss")
        con.load_extension("vss")
        con.execute("DROP TABLE IF EXISTS lyric_lines")
        con.execute("CREATE TABLE lyric_lines AS SELECT * FROM df")
        con.execute("CREATE INDEX lyric_embedding_idx ON lyric_lines USING HNSW (embedding)")
        con.close()
        return len(df)

    return build_database,


@app.cell
def _(SentenceTransformer, duckdb, model_name):
    def search(db_path, query: str, top_k: int = 5):
        model = SentenceTransformer(model_name)
        query_embedding = model.encode(query, normalize_embeddings=True).tolist()

        con = duckdb.connect(str(db_path))
        con.load_extension("vss")
        results = con.execute(
            """
            SELECT
                lyric,
                song,
                album,
                source_path,
                array_cosine_similarity(embedding, ?::FLOAT[]) AS score
            FROM lyric_lines
            ORDER BY array_cosine_distance(embedding, ?::FLOAT[])
            LIMIT ?
            """,
            [query_embedding, query_embedding, top_k],
        ).fetchdf()
        con.close()
        return results

    return search,


@app.cell
def _(mo):
    query = mo.ui.text(
        value="I am tired but still dramatic",
        label="What happened?",
        full_width=True,
    )
    top_k = mo.ui.slider(1, 10, value=5, label="How many lyric lines?")
    mo.vstack([query, top_k])
    return query, top_k


@app.cell
def _(build_database, data_dir, db_path, mo):
    rebuild = mo.ui.run_button(label="Rebuild lyric database")
    if rebuild.value or not db_path.exists():
        with mo.status.spinner("Building lyric database..."):
            n_lines = build_database(data_dir, db_path)
        mo.md(f"Built `{db_path.name}` with **{n_lines:,}** lyric lines.")
    else:
        mo.md(f"Using existing `{db_path.name}`. Click the button to rebuild it.")
    rebuild
    return rebuild,


@app.cell
def _(db_path, mo, query, search, top_k):
    if not db_path.exists():
        mo.md("Build the database first.")
    elif not query.value.strip():
        mo.md("Type something to search.")
    else:
        results = search(db_path, query.value.strip(), top_k.value)
        mo.vstack(
            [
                mo.md(
                    f"**{row.score:.3f}** — “{row.lyric}”  \\  \n*{row.song}* — {row.album}"
                )
                for row in results.itertuples()
            ]
        )
    return results if db_path.exists() and query.value.strip() else None


if __name__ == "__main__":
    app.run()
