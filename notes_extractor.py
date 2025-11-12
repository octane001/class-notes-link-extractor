import yt_dlp
import re
import os
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from textwrap import wrap

# Cache directory
CACHE_DIR = "cache"
os.makedirs(CACHE_DIR, exist_ok=True)

# ---------------------------
# Helper: Fetch individual video info
# ---------------------------
def fetch_video_info(video):
    video_id = video.get("id")
    video_title = video.get("title")
    video_url = f"https://www.youtube.com/watch?v={video_id}"

    with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
        try:
            info = ydl.extract_info(video_url, download=False)
            desc = info.get("description", "")
            match = re.search(r'Class\s*Notes\s*:\s*(https?://[^\s]+)', desc)
            return {
                "id": video_id,
                "title": video_title,
                "class_notes": match.group(1) if match else "Not found"
            }
        except Exception as e:
            return {"id": video_id, "title": video_title, "class_notes": f"Error: {e}"}

# ---------------------------
# Main extractor function
# ---------------------------
def extract_class_notes(playlist_url):
    # Check cache
    cache_file = os.path.join(CACHE_DIR, f"{hash(playlist_url)}.json")
    if os.path.exists(cache_file):
        with open(cache_file, "r") as f:
            return json.load(f)

    # Extract all videos (flat list for faster fetching)
    with yt_dlp.YoutubeDL({'extract_flat': True}) as ydl:
        playlist_info = ydl.extract_info(playlist_url, download=False)

    videos = playlist_info['entries']

    # Fetch concurrently (and maintain playlist order)
    results = [None] * len(videos)
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(fetch_video_info, v): i for i, v in enumerate(videos)}
        for future in as_completed(futures):
            index = futures[future]
            results[index] = future.result()

    data = {"playlist_title": playlist_info.get("title"), "results": results}

    # Cache results
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return data

# ---------------------------
# PDF Generator
# ---------------------------
def generate_pdf(playlist_title, results, output_path):
    c = canvas.Canvas(output_path, pagesize=A4)
    width, height = A4
    x_margin, y = inch, height - inch

    # Title
    c.setFont("Helvetica-Bold", 18)
    c.drawString(x_margin, y, f"Playlist: {playlist_title}")
    y -= 30
    c.setFont("Helvetica", 12)

    # Video entries
    for i, video in enumerate(results, 1):
        title = f"{i}. {video['title']}"
        link = video['class_notes']

        # Wrap text neatly
        wrapped_title = wrap(title, width=90)
        wrapped_link = wrap(f"Class Notes: {link}", width=90)

        # Page overflow
        if y < inch:
            c.showPage()
            c.setFont("Helvetica", 12)
            y = height - inch

        # Draw title
        for line in wrapped_title:
            c.drawString(x_margin, y, line)
            y -= 15

        # Draw link (blue if valid)
        if link.startswith("http"):
            c.setFillColorRGB(0, 0, 1)
            for line in wrapped_link:
                c.drawString(x_margin + 15, y, line)
                y -= 15
            # Make clickable
            c.linkURL(link, (x_margin + 15, y + 10, width - inch, y + 25), relative=0)
            c.setFillColorRGB(0, 0, 0)
        else:
            for line in wrapped_link:
                c.drawString(x_margin + 15, y, line)
                y -= 15

        y -= 10  # spacing

    c.save()
    return output_path
