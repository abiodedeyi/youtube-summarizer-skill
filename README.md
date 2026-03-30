# YouTube Summarizer — Claude Skill

A Claude Code skill that summarizes any YouTube video into key takeaways, a structured breakdown, and notable quotes.

## How It Works

1. You say: *"Summarize this YouTube video: [URL]"*
2. Claude fetches the transcript automatically (no API key needed)
3. You get back: key takeaways, section-by-section summary, and notable quotes

## Setup

1. **Install Claude Code** — [docs.anthropic.com](https://docs.anthropic.com/en/docs/claude-code)

2. **Copy the skill into your project:**
   ```bash
   cp -r .claude/skills/youtube-summarizer /your-project/.claude/skills/
   ```

3. **Install the transcript library:**
   ```bash
   pip install youtube-transcript-api
   ```

4. **Make sure `ANTHROPIC_API_KEY` is set** in your `.env` file or environment.

5. **Use it:**
   ```
   claude
   > Summarize this YouTube video: https://www.youtube.com/watch?v=...
   ```

That's it. Claude auto-detects the skill and runs it.

## What's Inside

```
.claude/skills/youtube-summarizer/
├── SKILL.md                          # Instructions (the brain)
└── scripts/
    └── summarize_youtube.py          # Transcript + summarization (the muscle)
```

- **SKILL.md** — Tells Claude when to activate and how to use the script
- **summarize_youtube.py** — Fetches transcript (free API, Apify fallback), summarizes via Claude API

## Run the Script Directly

```bash
python .claude/skills/youtube-summarizer/scripts/summarize_youtube.py "https://youtube.com/watch?v=..." --output summary.md
```

## Requirements

- Python 3.10+
- `youtube-transcript-api` (free, no API key)
- `ANTHROPIC_API_KEY` in your environment
- Optional: `APIFY_API_TOKEN` for fallback transcript fetching
