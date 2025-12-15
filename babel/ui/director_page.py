import streamlit as st
import asyncio
from babel.video_maker import VideoMaker

def render_director_page():
    st.header("🎬 导演中心 (Director Center)")
    
    if 'final_script' not in st.session_state:
        st.info("请先在「文案工坊」生成并确认脚本。")
        return

    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("当前脚本")
        st.code(st.session_state['final_script'][:200] + "...", language="text")
        
    with col2:
        st.subheader("参数设置")
        keywords = st.text_input("画面关键词 (Keywords)", value=st.session_state.get('script_topic', 'technology'))
        bgm_style = st.selectbox("BGM 风格", ["Cheerful", "Cinematic", "Tech", "Lo-Fi"])
    
    st.divider()
    
    if st.button("🎞️ 开始制作视频 (Action!)", type="primary"):
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        status_text.text("正在初始化...")
        progress_bar.progress(10)
        
        try:
            # We need to run async code here
            output_file = f"output/videos/{st.session_state.get('script_topic', 'output')}.mp4"
            
            async def run_production():
                maker = VideoMaker()
                status_text.text("正在生成配音与字幕...")
                progress_bar.progress(30)
                
                # Mocking progress updates would require callbacks in VideoMaker, 
                # for now we just run it.
                await maker.create_video(
                    st.session_state['final_script'],
                    st.session_state.get('script_style', 'xiaohongshu'),
                    keywords,
                    output_file
                )
                
            asyncio.run(run_production())
            
            progress_bar.progress(100)
            status_text.text("✅ 制作完成！")
            st.success(f"视频已保存至: {output_file}")
            st.video(output_file)
            
        except Exception as e:
            st.error(f"制作失败: {e}")
