from __future__ import annotations

import re
import subprocess
from pathlib import Path

import duckdb
import pandas as pd
from sentence_transformers import SentenceTransformer

DATASET_URL = "https://github.com/ishijo/Taylor-Swift-Lyrics.git"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


BOILERPLATE_PATTERNS = [
    r"^\d+\s+Contributors",
    r"^Translations",
    r"^See Taylor Swift Live",
    r"^Get tickets as low as",
    r"^You might also like",
    r"^Embed$",
    r"^\d+$",
]


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_data_dir() -> Path:
    return repo_root() / "data" / "Taylor-Swift-Lyrics"


def default_db_path() -> Path:
    return repo_root() / "taylor_swift.duckdb"


def ensure_dataset(data_dir: Path | None = None) -> Path:
    data_dir = data_dir or default_data_dir()
    if not data_dir.exists():
        data_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "--depth", "1", DATASET_URL, str(data_dir)],
            check=True,
        )
    return data_dir


def clean_line(raw_line: str) -> str | None:
    line = raw_line.strip()
    if not line:
        return None
    if line.startswith("[") and line.endswith("]"):
        return None
    if any(re.search(pattern, line) for pattern in BOILERPLATE_PATTERNS):
        return None
    line = re.sub(r"\s+", " ", line)
    if "Lyrics" in line[:160]:
        line = re.sub(r"^.*?Lyrics", "", line).strip()
    if len(line) < 12:
        return None
    return line


def nicer_name(path_stem: str) -> str:
    name = re.sub(r"_+", " ", path_stem).strip()
    return name or path_stem


def load_lyric_lines(data_dir: Path | None = None) -> list[dict]:
    data_dir = data_dir or default_data_dir()
    albums_dir = data_dir / "data" / "Albums"
    rows = []

    for txt_path in sorted(albums_dir.glob("*/*.txt")):
        album = nicer_name(txt_path.parent.name)
        song = nicer_name(txt_path.stem)
        text = txt_path.read_text(encoding="utf-8", errors="ignore")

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


def connect(db_path: Path | None = None):
    con = duckdb.connect(str(db_path or default_db_path()))
    con.install_extension("vss")
    con.load_extension("vss")
    con.execute("SET hnsw_enable_experimental_persistence = true")
    return con


def build_database(
    data_dir: Path | None = None,
    db_path: Path | None = None,
    limit: int | None = None,
) -> int:
    data_dir = ensure_dataset(data_dir)
    db_path = db_path or default_db_path()
    rows = load_lyric_lines(data_dir)
    if limit is not None:
        rows = rows[:limit]
    if not rows:
        raise RuntimeError("No lyric lines found. Check the dataset layout.")

    model = SentenceTransformer(MODEL_NAME)
    lyrics = [row["lyric"] for row in rows]
    embeddings = model.encode(
        lyrics,
        batch_size=64,
        show_progress_bar=True,
        normalize_embeddings=True,
    ).tolist()

    df = pd.DataFrame(rows)
    df["embedding"] = embeddings

    con = connect(db_path)
    con.execute("DROP TABLE IF EXISTS lyric_lines")
    con.execute(
        """
        CREATE TABLE lyric_lines (
            album TEXT,
            song TEXT,
            line_no INTEGER,
            lyric TEXT,
            source_path TEXT,
            embedding FLOAT[384]
        )
        """
    )
    con.execute(
        """
        INSERT INTO lyric_lines
        SELECT album, song, line_no, lyric, source_path, embedding::FLOAT[384]
        FROM df
        """
    )
    con.execute("CREATE INDEX lyric_embedding_idx ON lyric_lines USING HNSW (embedding)")
    con.close()
    return len(df)


def has_index(db_path: Path) -> bool:
    if not db_path.exists():
        return False
    con = connect(db_path)
    exists = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = 'lyric_lines'"
    ).fetchone()[0]
    con.close()
    return bool(exists)


def search(query: str, top_k: int = 5, db_path: Path | None = None) -> pd.DataFrame:
    db_path = db_path or default_db_path()
    if not has_index(db_path):
        build_database(db_path=db_path)

    model = SentenceTransformer(MODEL_NAME)
    query_embedding = model.encode(query, normalize_embeddings=True).tolist()

    con = connect(db_path)
    results = con.execute(
        """
        SELECT
            lyric,
            song,
            album,
            source_path,
            array_cosine_similarity(embedding, ?::FLOAT[384]) AS score
        FROM lyric_lines
        ORDER BY array_cosine_distance(embedding, ?::FLOAT[384])
        LIMIT ?
        """,
        [query_embedding, query_embedding, top_k],
    ).fetchdf()
    con.close()
    return results
