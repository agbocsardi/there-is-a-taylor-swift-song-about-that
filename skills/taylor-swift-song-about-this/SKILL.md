# Taylor Swift Song About This

Use this skill when someone says or implies: "Taylor Swift has a song about this", asks for a Taylor Swift lyric matching a situation, or wants the meme version of a phrase.

## What it does

Runs the local repo's CLI to find Taylor Swift lyric lines semantically close to the user's phrase.

## Hard rules

- Use the local CLI. Don't invent lyric matches from memory.
- Return only short lyric snippets, not full songs or large excerpts.
- Mention the song and album when available.
- Keep the answer meme-sized unless the user asks for analysis.
- If the local database is missing, let the CLI build it.

## Command

From the repo root:

```bash
uv run taylor-song-about-this search "<user phrase>" --top-k 5
```

## Response shape

Use this format:

> Taylor Swift has a song about this: “short lyric snippet”
>
> — *Song* / Album

If the top result is weird, choose the funniest plausible result from the top 5 rather than blindly using rank 1.

## Legal note

Lyrics are copyrighted. This tool is for local/personal experimentation. Don't redistribute the lyric corpus, generated database, or substantial lyric excerpts.
