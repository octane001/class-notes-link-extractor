import streamlit as st
from notes_extractor import extract_class_notes, generate_pdf
import tempfile
import os

st.set_page_config(page_title="YouTube Class Notes Extractor", page_icon="🎓", layout="centered")

st.title("🎓 YouTube Playlist Class Notes Extractor")
st.markdown(
    """
    Paste a **YouTube Playlist URL** below to automatically extract all  
    "Class Notes" links from each video and generate a downloadable **PDF report**.
    """
)

# Input field for playlist URL
playlist_url = st.text_input("🔗 Enter YouTube Playlist URL:")

# When user clicks Extract Notes
if st.button("🚀 Extract Notes"):
    if not playlist_url.strip():
        st.warning("⚠️ Please enter a valid YouTube playlist URL.")
    else:
        with st.spinner("Fetching playlist details... ⏳"):
            data = extract_class_notes(playlist_url)

        playlist_title = data["playlist_title"]
        results = data["results"]

        st.success(f"✅ Extracted {len(results)} videos from **{playlist_title}**")

        # Display results in Streamlit
        for i, video in enumerate(results, 1):
            st.markdown(f"**{i}. {video['title']}**")
            if video["class_notes"].startswith("http"):
                st.markdown(f"[📘 Class Notes Link]({video['class_notes']})")
            else:
                st.write(video["class_notes"])
            st.write("---")

        # --- Generate a temporary PDF for download ---
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            generate_pdf(playlist_title, results, tmp_file.name)
            tmp_path = tmp_file.name

        # Provide download button
        with open(tmp_path, "rb") as f:
            st.download_button(
                label="📄 Download Extracted Class Notes PDF",
                data=f,
                file_name=f"{playlist_title}.pdf",
                mime="application/pdf"
            )

        st.info("✅ PDF generated successfully. You can safely close this tab after downloading.")
