import streamlit as st
import os

def render_sidebar():
    st.sidebar.title("📂 素材库 (Library)")
    
    tabs = st.sidebar.tabs(["🎵 音乐", "🖼️ 图片", "📹 视频"])
    
    with tabs[0]:
        st.caption("Music & SFX")
        if os.path.exists("assets/music"):
            files = os.listdir("assets/music")
            for f in files:
                if f.endswith((".mp3", ".wav")):
                    st.text(f)
                    st.audio(os.path.join("assets/music", f))
    
    with tabs[1]:
        st.caption("Images")
        if os.path.exists("assets/inserts"):
            files = os.listdir("assets/inserts")
            for f in files:
                if f.endswith((".jpg", ".png")):
                    st.image(os.path.join("assets/inserts", f), caption=f)
    
    with tabs[2]:
        st.caption("Videos (Output)")
        if os.path.exists("output/videos"):
            files = os.listdir("output/videos")
            for f in files:
                if f.endswith(".mp4"):
                    st.text(f)
                    # Use a button to play to save resources? Or just video player
                    st.video(os.path.join("output/videos", f))
