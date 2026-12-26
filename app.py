import os
import re
import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

# Page configuration
st.set_page_config(page_title="YouTube Video Lyrics Writer", page_icon="🎵", layout="centered")
st.title("🎵 YouTube Video Lyrics Writer")
st.write("Paste a YouTube link to extract its exact lyrics line by line—no downloading required.")

# Sidebar for Groq API Key
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        value=os.environ.get("GROQ_API_KEY", ""),
        help="Get your free API key from https://console.groq.com",
    )
    include_timestamps = st.checkbox("Include timestamps", value=False)
    st.markdown("---")
    st.markdown("**How it works:**\n1. Extracts captions directly via URL.\n2. Uses Groq's free `llama-3.3-70b-versatile` model to clean and format the lyrics.")


def extract_video_id(url: str) -> str | None:
    """Extracts the 11-character YouTube video ID from standard, short, or embed URLs."""
    pattern = r"(?:v=|\/)([0-9A-Za-z_-]{11}).*"
    match = re.search(pattern, url)
    return match.group(1) if match else None


def format_timestamp(seconds: float) -> str:
    """Converts seconds into [MM:SS] format."""
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    return f"[{mins:02d}:{secs:02d}]"


def fetch_captions(video_id: str, show_timestamps: bool) -> str:
    """Fetches captions directly from YouTube without downloading any media."""
    ytt_api = YouTubeTranscriptApi()
    transcript = ytt_api.fetch(video_id)

    lines = []
    for snippet in transcript:
        text = snippet.text.replace("\n", " ").strip()
        if text:
            if show_timestamps:
                ts = format_timestamp(snippet.start)
                lines.append(f"{ts} {text}")
            else:
                lines.append(text)
    return "\n".join(lines)


def format_lyrics_with_groq(raw_captions: str, client: Groq) -> str:
    """Formats raw YouTube captions into clean line-by-line lyrics using Groq."""
    prompt = (
        "You are an exact lyrics formatter. Below are raw captions extracted from a YouTube music video. "
        "Clean up caption artifacts (like [Music] tags if unnecessary, or awkward line breaks) and present the exact lyrics line by line. "
        "Rules:\n"
        "- Do NOT rewrite, summarize, or change the actual sung words.\n"
        "- Put each lyric phrase on its own line.\n"
        "- Keep timestamps at the beginning of each line if they are present.\n"
        "- Return ONLY the lyrics with no introductory or concluding text.\n\n"
        f"Raw Captions:\n{raw_captions}"
    )

    chat_completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
    )
    return chat_completion.choices[0].message.content.strip()


# Main UI
youtube_url = st.text_input("YouTube Video URL", placeholder="https://www.youtube.com/watch?v=...")

if st.button("Get Lyrics", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API Key in the sidebar.")
    elif not youtube_url.strip():
        st.warning("Please paste a valid YouTube link.")
    else:
        video_id = extract_video_id(youtube_url.strip())
        if not video_id:
            st.error("Could not find a valid YouTube Video ID in that link.")
        else:
            try:
                with st.spinner("Fetching captions from YouTube..."):
                    raw_text = fetch_captions(video_id, include_timestamps)

                with st.spinner("Formatting exact lyrics with Groq..."):
                    client = Groq(api_key=api_key)
                    lyrics = format_lyrics_with_groq(raw_text, client)

                st.subheader("🎶 Extracted Lyrics")
                st.text_area("Exact Lyrics (Line by Line)", value=lyrics, height=400)
                st.download_button(
                    label="Download Lyrics (.txt)",
                    data=lyrics,
                    file_name=f"{video_id}_lyrics.txt",
                    mime="text/plain",
                )
            except Exception as e:
                st.error(f"Could not extract captions: {e}\n\nNote: This video might not have captions/subtitles enabled.")
