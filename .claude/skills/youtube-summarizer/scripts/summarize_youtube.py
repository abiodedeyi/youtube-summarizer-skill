#!/usr/bin/env python3
"""
Fetch YouTube video transcripts and generate structured summaries with key takeaways.

Usage:
    python3 summarize_youtube.py "https://youtube.com/watch?v=..." ["URL2" ...]
    python3 summarize_youtube.py "URL" --output summary.md
"""

import os
import sys
import argparse
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

MODEL = "claude-sonnet-4-5-20250929"


def extract_video_id(url):
    """Extract YouTube video ID from various URL formats."""
    if not url:
        return None
    url = url.strip()
    if "youtu.be/" in url:
        return url.split("youtu.be/")[1].split("?")[0].split("&")[0]
    elif "watch?v=" in url:
        return url.split("v=")[1].split("&")[0]
    elif "/embed/" in url:
        return url.split("/embed/")[1].split("?")[0]
    elif "youtube.com/v/" in url:
        return url.split("/v/")[1].split("?")[0]
    elif "/shorts/" in url:
        return url.split("/shorts/")[1].split("?")[0]
    elif "/live/" in url:
        return url.split("/live/")[1].split("?")[0]
    elif "youtube.com" in url or "youtu.be" in url:
        print(f"  Warning: unrecognized YouTube URL format: {url}", file=sys.stderr)
        return None
    else:
        # Assume it's already a video ID (11-char alphanumeric)
        return url.split("?")[0].split("&")[0]


def fetch_transcript_free(video_id):
    """Fetch transcript using youtube-transcript-api (free, no API key)."""
    if not video_id:
        return None

    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        ytt_api = YouTubeTranscriptApi()
        transcript = ytt_api.fetch(video_id)
        parts = [snippet.text for snippet in transcript.snippets]
        return " ".join(parts)
    except Exception as e:
        print(f"  youtube-transcript-api error for {video_id}: {str(e)[:120]}", file=sys.stderr)
        return None


def fetch_transcript_apify(video_id, apify_client):
    """Fetch transcript using Apify (karamelo/youtube-transcripts)."""
    if not video_id:
        return None, None

    video_url = f"https://www.youtube.com/watch?v={video_id}"

    try:
        run = apify_client.actor("karamelo/youtube-transcripts").call(
            run_input={"urls": [video_url]},
            timeout_secs=120,
        )

        dataset_items = list(
            apify_client.dataset(run["defaultDatasetId"]).iterate_items()
        )

        if dataset_items:
            data = dataset_items[0]
            captions = data.get("captions", [])
            title = data.get("title", "")

            if captions and isinstance(captions, list):
                # Handle both string captions and dict captions ({text, start, dur})
                parts = []
                for c in captions:
                    if isinstance(c, str):
                        parts.append(c)
                    elif isinstance(c, dict):
                        parts.append(c.get("text", ""))
                    else:
                        parts.append(str(c))
                return " ".join(parts), title

        return None, None
    except Exception as e:
        print(f"  Apify error for {video_id}: {str(e)[:120]}", file=sys.stderr)
        return None, None


def fetch_transcript(video_id, apify_client=None):
    """Fetch transcript with fallback: free API first, then Apify."""
    if not video_id:
        return None, None

    # Try free method first (no API key needed)
    transcript = fetch_transcript_free(video_id)
    if transcript:
        return transcript, None

    # Fall back to Apify if available
    if apify_client:
        print("  Free transcript failed, trying Apify...", file=sys.stderr)
        return fetch_transcript_apify(video_id, apify_client)

    return None, None


def summarize_transcript(transcript, anthropic_client, video_title=""):
    """Summarize transcript using Claude API."""
    title_context = f'Video title: "{video_title}"\n\n' if video_title else ""

    prompt = f"""{title_context}Transcript:
{transcript[:100000]}

Analyze this YouTube video transcript and produce a structured summary.

Output exactly this format (use markdown):

## Key Takeaways
- (5-7 bullet points capturing the most important insights, arguments, or lessons)

## Summary
(Break the video into logical sections. For each section, write a short paragraph explaining what was covered and why it matters.)

## Notable Quotes
- (2-4 direct or near-direct quotes that are especially memorable or impactful. If none stand out, skip this section.)
"""

    try:
        message = anthropic_client.messages.create(
            model=MODEL,
            max_tokens=2000,
            temperature=0.3,
            system="You are an expert at distilling long-form video content into clear, actionable summaries. Be concise but thorough. Prioritize insights the viewer can act on.",
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text
    except Exception as e:
        print(f"  Error from Claude API: {e}", file=sys.stderr)
        return f"**[Summarization failed]** {e}"


def main():
    parser = argparse.ArgumentParser(description="Summarize YouTube videos from their transcripts.")
    parser.add_argument("urls", nargs="+", help="YouTube video URLs or IDs")
    parser.add_argument("--output", "-o", help="Save summaries to a markdown file")
    args = parser.parse_args()

    # Anthropic key is required
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key:
        print("Error: ANTHROPIC_API_KEY not found in environment.", file=sys.stderr)
        sys.exit(1)

    # Apify is optional (free transcript API is preferred)
    apify_token = os.getenv("APIFY_API_TOKEN")
    apify_client = None
    if apify_token:
        try:
            from apify_client import ApifyClient
            apify_client = ApifyClient(apify_token)
        except ImportError:
            pass

    anthropic_client = Anthropic(api_key=anthropic_key)
    all_output = []

    for url in args.urls:
        video_id = extract_video_id(url)
        if not video_id:
            print(f"Skipping: could not extract video ID from {url}")
            all_output.append(f"# {url}\n\nCould not extract video ID.\n")
            continue

        print(f"Processing: {url} (ID: {video_id})")

        print("  Fetching transcript...")
        transcript, title = fetch_transcript(video_id, apify_client)

        if not transcript:
            msg = f"# {url}\n\nNo transcript available for this video.\n"
            print("  No transcript found.")
            all_output.append(msg)
            continue

        display_title = title or video_id
        print(f"  Title: {display_title}")
        print("  Summarizing...")

        summary = summarize_transcript(transcript, anthropic_client, title)

        video_url = f"https://www.youtube.com/watch?v={video_id}"
        block = f"# {display_title}\n\n**URL:** {video_url}\n\n{summary}\n"
        all_output.append(block)
        print(f"  Done.\n")

    # Combine output
    full_output = "\n---\n\n".join(all_output)

    if args.output:
        os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(full_output)
        print(f"Saved to {args.output}")
    else:
        print("\n" + "=" * 60)
        print(full_output)


if __name__ == "__main__":
    main()
