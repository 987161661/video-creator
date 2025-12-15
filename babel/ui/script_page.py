import streamlit as st
from babel.transcoder import Transcoder
import asyncio

def render_script_page():
    st.header("✍️ 文案工坊 (Script Workshop)")
    
    # Check if topic was passed from Radar
    default_topic = st.session_state.get('current_topic', "")
    
    with st.container():
        col1, col2 = st.columns([1, 1])
        with col1:
            topic = st.text_input("视频主题 (Topic)", value=default_topic)
        with col2:
            style = st.selectbox("风格 (Style)", ["xiaohongshu", "tech_blogger", "news_flash"])
            
    content_input = st.text_area("原始素材 (Raw Content)", height=150, placeholder="粘贴文章内容或 URL...")
    
    if st.button("📝 生成脚本 (Generate Script)"):
        if not topic:
            st.error("请输入主题！")
            return
            
        with st.spinner("AI 正在疯狂码字中..."):
            try:
                # Resolve API Key for Script Generation
                # Priority: OpenAI > DeepSeek > Qwen > ChatGLM > Grok > Gemini (Gemini might need special handling in Transcoder if it uses OpenAI client, but Google provides OpenAI-compatible endpoint usually)
                api_key = None
                base_url = None
                model = "default"

                if st.session_state.get('api_openai_key'):
                    api_key = st.session_state['api_openai_key']
                    base_url = st.session_state['api_openai_base']
                    model = "gpt-4o-mini"
                elif st.session_state.get('api_deepseek_key'):
                    api_key = st.session_state['api_deepseek_key']
                    base_url = st.session_state['api_deepseek_base']
                    model = "deepseek-chat"
                elif st.session_state.get('api_qwen_key'):
                    api_key = st.session_state['api_qwen_key']
                    base_url = st.session_state['api_qwen_base']
                    model = "qwen-turbo"
                elif st.session_state.get('api_chatglm_key'):
                    api_key = st.session_state['api_chatglm_key']
                    base_url = st.session_state['api_chatglm_base']
                    model = "glm-4"
                elif st.session_state.get('api_grok_key'):
                    api_key = st.session_state['api_grok_key']
                    base_url = st.session_state['api_grok_base']
                    model = "grok-beta"
                
                transcoder = Transcoder(api_key=api_key, base_url=base_url, model=model)
                # Mock async call wrapper if needed or call directly
                # script = transcoder.transcode(topic, content_input, style)
                # Since Transcoder is synchronous currently in the code I read earlier:
                script = transcoder.transcode(topic, content_input, style)
                st.session_state['generated_script'] = script
                st.success("脚本生成成功！")
            except Exception as e:
                st.error(f"生成失败: {e}")

    # Script Editor
    if 'generated_script' in st.session_state:
        st.subheader("脚本编辑 (Editor)")
        final_script = st.text_area("请确认脚本内容 (Markdown)", value=st.session_state['generated_script'], height=400)
        
        col1, col2 = st.columns([1, 3])
        with col1:
            if st.button("💾 保存并发送至制作"):
                st.session_state['final_script'] = final_script
                st.session_state['script_style'] = style
                st.session_state['script_topic'] = topic
                st.session_state['active_tab'] = "Director"
                st.success("已发送至导演中心！")
                st.rerun()
