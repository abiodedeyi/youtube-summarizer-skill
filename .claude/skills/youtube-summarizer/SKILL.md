---
name: "youtube-summarizer"
description: "Summarize YouTube videos. Fetches the transcript and returns key takeaways, main arguments, and a structured summary."
category: "video-design"
metadata:
  sequence: 3
  version: "1.0.0"
allowed-tools: "Bash, Read, Write, Edit, Glob, Grep"
---

# YouTube Video Summarizer

## When to Use
When the user wants to:
- Summarize a YouTube video
- Get key takeaways from a video
- Extract the main points from a YouTube link
- Understand what a video covers without watching it

## Flow

1. User provides one or more YouTube URLs
2. Run the summarizer script:
   ```bash
   python3 .claude/skills/youtube-summarizer/scripts/summarize_youtube.py "URL1" "URL2" ...
   ```
3. Script fetches transcript via Apify, summarizes via Claude API
4. Present the summary to the user

### Optional: Save to file
Add `--output <path>` to save summaries to a markdown file:
```bash
python3 .claude/skills/youtube-summarizer/scripts/summarize_youtube.py "URL" --output .tmp/summary.md
```

## Requirements
- `APIFY_API_TOKEN` — for transcript fetching
- `ANTHROPIC_API_KEY` — for summarization

## Output Format
For each video, the script returns:
- **Title** (from transcript metadata if available)
- **Key Takeaways** — 5-7 bullet points of the most important insights
- **Summary** — structured section-by-section breakdown
- **Notable Quotes** — any standout statements worth remembering

## Learnings
- Apify actor `karamelo/youtube-transcripts` returns captions as an array of strings
- Some videos have no transcript (auto-captions disabled) — script handles gracefully
- Truncate transcript to 100k chars before sending to Claude to stay within limits
