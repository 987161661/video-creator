import streamlit as st
import time
from babel.modules.llm import LLMClient
from babel.fetcher import Fetcher

def render_analysis_page():
    st.header("🧠 选题分析 (Topic Analysis)")
    
    # 1. Input Context
    if 'current_topic' not in st.session_state:
        st.info("请先在「热点嗅探」中选择一个话题。")
        if st.button("前往热点嗅探"):
            st.session_state['active_tab'] = "Radar"
            st.rerun()
        return

    topic = st.session_state['current_topic']
    url = st.session_state.get('current_content_url', '')
    
    st.subheader(f"📌 {topic}")
    
    content = ""
    if url:
        st.caption(f"🔗 来源: {url}")
        
        # Auto-Fetch Logic
        if 'analysis_content' not in st.session_state or st.session_state.get('last_analyzed_url') != url:
            with st.spinner("🕷️ 正在抓取页面内容 (Fetching Content)..."):
                try:
                    fetcher = Fetcher()
                    content = fetcher.fetch_content(url)
                    st.session_state['analysis_content'] = content
                    st.session_state['last_analyzed_url'] = url
                except Exception as e:
                    st.error(f"抓取失败: {e}")
                    content = ""
        else:
            content = st.session_state['analysis_content']
            
        if not content:
            st.warning("无法获取内容，后续分析将仅基于标题进行。")
    else:
        st.caption("无来源链接，仅基于标题分析。")

    st.divider()

    # Helper: Resolve Model from Global Settings
    def get_analysis_model():
        # Default preference
        pref = st.session_state.get('pref_radar_model', "Qwen (通义千问)") 
        
        mapping = {
            "Qwen (通义千问)": ("api_qwen_key", "api_qwen_base", "qwen-turbo", "Qwen"),
            "DeepSeek (深度求索)": ("api_deepseek_key", "api_deepseek_base", "deepseek-chat", "DeepSeek"),
            "Gemini (Google)": ("api_gemini_key", "api_gemini_base", "gemini-pro", "Gemini"),
            "OpenAI (GPT-4)": ("api_openai_key", "api_openai_base", "gpt-4", "OpenAI"),
            "ChatGLM (智谱)": ("api_chatglm_key", "api_chatglm_base", "glm-4", "ChatGLM"),
            "Grok (xAI)": ("api_grok_key", "api_grok_base", "grok-beta", "Grok")
        }
        return mapping.get(pref, ("api_openai_key", "api_openai_base", "gpt-3.5-turbo", "OpenAI"))

    key_var, base_var, model_name, display_name = get_analysis_model()
    api_key = st.session_state.get(key_var)
    base_url = st.session_state.get(base_var)
    
    if not api_key:
        st.warning(f"⚠️ {display_name} API Key 未配置。请在设置中配置，或切换模型。")
        return

    llm = LLMClient(api_key=api_key, base_url=base_url, model_name=model_name)
    
    # Context to use
    context_text = content[:15000] if content else f"Topic: {topic}"

    # Determine language
    user_lang = st.session_state.get('pref_lang', 'Simplified Chinese')
    lang_prompt = "Please respond in Simplified Chinese (简体中文)." if "Chinese" in user_lang or "中文" in user_lang else "Please respond in English."

    # Tabs
    tab1, tab2, tab3 = st.tabs(["📊 综合简报", "❤️ 情感与舆情", "📝 内容策划"])
    
    # Define Layout: 2 Columns (Main Content | Side Analysis)
    c_main, c_side = st.columns([2.5, 1])

    # --- Side Analysis (Viral Potential) ---
    with c_side:
        st.markdown("### 📈 传播潜力")
        
        # Check if we have cached viral data for this url
        viral_key = f"viral_{url}"
        if viral_key not in st.session_state:
            with st.spinner("AI 正在评估传播潜力..."):
                prompt = f"""
                Analyze the viral potential of this topic.
                {lang_prompt}
                
                Output JSON format ONLY:
                {{
                    "viral_score": 85,
                    "sentiment_positivity": 70,
                    "controversy_score": 40,
                    "target_audience": ["Tech Enthusiasts", "Early Adopters", "Industry Analysts"]
                }}
                
                Content:
                {context_text[:5000]}
                """
                try:
                    res = llm.generate(prompt, system_prompt="You are a social media growth hacker. Return ONLY JSON. Be specific with target audience.")
                    import json
                    clean_res = res.replace("```json", "").replace("```", "").strip()
                    data = json.loads(clean_res)
                    st.session_state[viral_key] = data
                except Exception as e:
                    st.warning(f"传播力分析暂不可用: {e}")
                    st.session_state[viral_key] = {}
        
        # Render Charts
        v_data = st.session_state.get(viral_key, {})
        if v_data:
            score = v_data.get('viral_score', 0)
            st.metric("🔥 病毒传播指数 (Viral Score)", f"{score}/100")
            
            # Pie Chart for Sentiment/Composition
            import plotly.graph_objects as go
            
            # Simulated breakdown for visualization if not detailed enough
            labels = ['正向情绪', '争议性', '其他']
            values = [v_data.get('sentiment_positivity', 50), v_data.get('controversy_score', 30), 20]
            
            fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=.3)])
            fig.update_layout(
                margin=dict(t=0, b=0, l=0, r=0), 
                height=250,
                width=250,  # Fixed size
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig, use_container_width=False) # Fixed size, not container width
            
            st.markdown("**🎯 核心受众 (Target Audience):**")
            for aud in v_data.get('target_audience', []):
                st.markdown(f"- {aud}")
    
    # --- Main Content Tabs ---
    with c_main:
        # Tab 1: Comprehensive Report
        with tab1:
            st.markdown("#### 深度解读")
            report_key = f"report_{url}"
            
            if report_key not in st.session_state:
                with st.spinner(f"🤖 {display_name} 正在生成简报..."):
                    prompt = f"""
                    Please perform a comprehensive deep analysis of the following content.
                    Target Audience: Tech enthusiasts, Investors, and Developers.
                    {lang_prompt}
                    
                    Structure:
                    1. **Executive Summary**: A concise paragraph summarizing the core value.
                    2. **Key Insights**: 3-5 bullet points of the most important facts.
                    3. **Critical Analysis**: Strengths, weaknesses, or potential impact.
                    
                    Content:
                    {context_text}
                    """
                    try:
                        analysis = llm.generate(prompt, system_prompt="You are a professional tech analyst.")
                        st.session_state[report_key] = analysis
                    except Exception as e:
                        st.error(f"分析失败: {e}")
            
            if report_key in st.session_state:
                st.markdown(st.session_state[report_key])
                if st.button("🔄 重新生成 (Regenerate Report)", key="regen_report"):
                    del st.session_state[report_key]
                    st.rerun()
        
        # Tab 2: Sentiment
        with tab2:
            st.markdown("#### 舆情分析")
            sentiment_key = f"sentiment_{url}"
            
            if sentiment_key not in st.session_state:
                 with st.spinner(f"❤️ 正在分析情感倾向..."):
                    prompt = f"""
                    Analyze the sentiment and emotional tone of the following content.
                    {lang_prompt}
                    
                    Output Format:
                    - **Sentiment Score**: (0-10, where 0 is negative, 10 is positive)
                    - **Dominant Emotion**: (e.g., Excitement, Fear, Skepticism, Neutral)
                    - **Audience Reaction Prediction**: How would the general public likely react?
                    - **Controversial Points**: Any potential points of argument?
                    
                    Content:
                    {context_text}
                    """
                    try:
                        res = llm.generate(prompt, system_prompt="You are an expert in sentiment analysis and public opinion.")
                        st.session_state[sentiment_key] = res
                    except Exception as e:
                        st.error(f"分析失败: {e}")
            
            if sentiment_key in st.session_state:
                st.markdown(st.session_state[sentiment_key])
                if st.button("🔄 重新生成 (Regenerate Sentiment)", key="regen_sentiment"):
                    del st.session_state[sentiment_key]
                    st.rerun()
                 
        # Tab 3: Content Plan (Video & Article)
        with tab3:
            st.markdown("#### 内容策划方案 (Content Strategy)")
            
            # Content plans are generated on demand usually, but we can auto-generate one default (e.g. Video)
            # Or keep buttons for specific types. Let's keep buttons but make them auto-trigger if not present?
            # User said "should be able to automatically generate". Let's auto-generate both? 
            # Generating both might be slow. Let's auto-generate Video Plan by default as it's the main app purpose.
            
            plan_key = f"plan_video_{url}"
            if plan_key not in st.session_state:
                 with st.spinner(f"🎬 正在策划视频方案..."):
                    prompt = f"""
                    Based on this content, propose a short video creation plan.
                    {lang_prompt}
                    
                    Structure:
                    1. **Hook**: The first 3 seconds to grab attention.
                    2. **Core Message**: The one thing viewers should remember.
                    3. **Visual Ideas**: 3 suggestions for B-roll or visuals.
                    4. **Call to Action**: What should viewers do/comment?
                    
                    Content:
                    {context_text}
                    """
                    try:
                        res = llm.generate(prompt, system_prompt="You are a creative video director and content strategist.")
                        st.session_state[plan_key] = res
                        st.session_state['last_plan'] = res
                        st.session_state['last_plan_type'] = 'video'
                    except Exception as e:
                        st.error(f"分析失败: {e}")

            if plan_key in st.session_state:
                st.info("默认已生成视频策划方案。如需文章策划，请点击下方按钮。")
                st.markdown(st.session_state[plan_key])
            
            st.divider()
            c_p1, c_p2 = st.columns(2)
            with c_p1:
                if st.button("🔄 重新策划视频 (Regen Video)", key="regen_video", use_container_width=True):
                    del st.session_state[plan_key]
                    st.rerun()
            with c_p2:
                if st.button("✍️ 生成文章策划 (Gen Article)", key="gen_article", use_container_width=True):
                     with st.spinner(f"✍️ 正在策划文章大纲..."):
                        prompt = f"""
                        Based on this content, propose a structure for a comprehensive article/blog post.
                        {lang_prompt}
                        
                        Structure:
                        1. **Catchy Titles**: 3 options (Click-worthy but accurate).
                        2. **Outline**: Introduction, Main Sections (H2 headers), Conclusion.
                        3. **Key Takeaways**: What value does the reader get?
                        4. **Tone & Style**: Suggested tone (e.g., Professional, Witty, Deep Dive).
                        
                        Content:
                        {context_text}
                        """
                        try:
                            res = llm.generate(prompt, system_prompt="You are a professional editor and content strategist.")
                            st.markdown(res) # Just show it temporarily or store it?
                            # Let's store it in a temp key to display
                            st.session_state[f"plan_article_{url}"] = res
                            st.session_state['last_plan'] = res
                            st.session_state['last_plan_type'] = 'article'
                            st.rerun()
                        except Exception as e:
                            st.error(f"分析失败: {e}")
            
            # Show Article Plan if exists
            if f"plan_article_{url}" in st.session_state:
                st.markdown("---")
                st.markdown("### 📄 文章策划案")
                st.markdown(st.session_state[f"plan_article_{url}"])



    st.divider()
    # Bottom Action
    if st.button("🚀 以此创建项目 (Create Project)", type="primary", use_container_width=True):
        st.session_state['script_topic'] = topic
        st.session_state['script_context'] = content[:5000] if content else topic
        # Also pass the video plan if it exists
        if 'last_plan' in st.session_state:
            st.session_state['script_outline'] = st.session_state['last_plan']
            st.session_state['script_type'] = st.session_state.get('last_plan_type', 'video')
            
        st.session_state['active_tab'] = "Script"
        st.rerun()
