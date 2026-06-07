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
    import marimo as mo

    from taylor_song.core import build_database, default_db_path, search

    return build_database, default_db_path, mo, search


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
def _(build_database, default_db_path, mo):
    db_path = default_db_path()
    build_limit = mo.ui.number(
        value=300,
        start=1,
        stop=100000,
        label="Build limit; 300 for smoke test, blank/full rebuild from CLI for whole corpus",
    )
    rebuild = mo.ui.run_button(label="Rebuild lyric database")
    if rebuild.value or not db_path.exists():
        with mo.status.spinner("Building lyric database..."):
            n_lines = build_database(db_path=db_path, limit=int(build_limit.value))
        mo.md(f"Built `{db_path.name}` with **{n_lines:,}** lyric lines.")
    else:
        mo.md(f"Using existing `{db_path.name}`. Click the button to rebuild it.")
    mo.vstack([build_limit, rebuild])
    return db_path, rebuild


@app.cell
def _(db_path, mo, query, search, top_k):
    if not db_path.exists():
        mo.md("Build the database first.")
    elif not query.value.strip():
        mo.md("Type something to search.")
    else:
        results = search(query.value.strip(), top_k.value, db_path=db_path)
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
