import streamlit as st
from babel.modules.radar import RadarService
from babel.modules.llm import LLMClient
from babel.fetcher import Fetcher
import time
import json

# Initialize Backend
radar_service = RadarService()

def render_radar():
    # 1. Header & Action Area (Compact Layout)
    c_head, c_act = st.columns([2, 1])
    with c_head:
        st.header("🔥 热点嗅探 (Radar)")
    with c_act:
        # Action Button Right Next to Header
        start_btn = st.button("📡 开始嗅探 (Start Scan)", type="primary")

    # 2. Configuration (Platform vs Topic) - Using Radio for explicit mode
    mode = st.radio("嗅探模式 (Scan Mode)", ["🌍 按平台 (By Platform)", "🏷️ 按选题 (By Topic)"], horizontal=True)
    
    target_name = None
    
    if mode == "🌍 按平台 (By Platform)":
        # Platform Selection
        regions = radar_service.get_platforms()
        
        c1, c2 = st.columns(2)
        with c1:
            sel_region = st.selectbox("平台类别 (Category)", regions)
        with c2:
            source_names = radar_service.get_sources_by_platform(sel_region)
            sel_source = st.selectbox("目标网站 (Website)", source_names, key="radar_platform_site")
            target_name = sel_source

    else:
        # Topic Selection
        topics = ["Technology", "Finance", "Programming", "AI & Data", "General News"] 
        c1, c2 = st.columns(2)
        with c1:
            sel_topic = st.selectbox("选题方向 (Topic)", topics, key="radar_topic_sel")
        with c2:
            sites = radar_service.get_sources_by_topic(sel_topic)
            # Add "All" option
            site_options = ["⚡ 聚合所有 (All Sources)"] + sites
            sel_site = st.selectbox("目标网站 (Website)", site_options, key="radar_topic_site")
            
            if "聚合" in sel_site:
                target_name = sel_topic
            else:
                target_name = sel_site

    # Special Input for Reddit
    subreddit_input = "popular"
    if target_name == "Reddit":
        subreddit_input = st.text_input("Subreddit", value="popular", help="Enter subreddit name without r/")

    # Advanced Config Expander
    with st.expander("⚙️ 高级参数 (Advanced)", expanded=False):
         c_adv1, c_adv2 = st.columns([1, 1])
         with c_adv1:
             count = st.slider("获取数量", 5, 30, 10)
         with c_adv2:
             keyword = st.text_input("关键词过滤", placeholder="Optional...")
         
         # Translation Toggle (Default OFF in Auto, ON in Manual)
         is_auto = st.session_state.get('auto_radar', False)
         enable_translate = st.checkbox("启用翻译 (Translate Summary)", value=not is_auto, help="是否将总结翻译为中文。自动模式默认关闭以提高速度。")

    st.divider()

    # Helper: Resolve Model from Global Settings
    def get_radar_model():
        # Default preference
        pref = st.session_state.get('pref_radar_model', "Qwen (通义千问)")
        
        # Map pref to key/base/model
        # Options: ["Qwen (通义千问)", "DeepSeek (深度求索)", "Gemini (Google)", "OpenAI (GPT-4)", "ChatGLM (智谱)", "Grok (xAI)"]
        if "Qwen" in pref: return ("api_qwen_key", "api_qwen_base", "qwen-turbo", "Qwen")
        if "DeepSeek" in pref: return ("api_deepseek_key", "api_deepseek_base", "deepseek-chat", "DeepSeek")
        if "Gemini" in pref: return ("api_gemini_key", "api_gemini_base", "gemini-1.5-flash", "Gemini")
        if "OpenAI" in pref: return ("api_openai_key", "api_openai_base", "gpt-4o", "OpenAI")
        if "ChatGLM" in pref: return ("api_chatglm_key", "api_chatglm_base", "glm-4", "ChatGLM")
        if "Grok" in pref: return ("api_grok_key", "api_grok_base", "grok-beta", "Grok")
        
        # Fallback to Qwen if something weird happens
        return ("api_qwen_key", "api_qwen_base", "qwen-turbo", "Qwen")

    # Helper for Summary Generation
    def run_ai_summary(results_to_process):
        key_var, base_var, model_name, display_name = get_radar_model()
        
        api_key = st.session_state.get(key_var)
        base_url = st.session_state.get(base_var)
        
        if not api_key:
            st.error(f"⚠️ {display_name} API Key 未配置，无法生成总结。请在设置中配置。")
            return

        try:
            llm = LLMClient(api_key=api_key, base_url=base_url, model_name=model_name)
            
            # Batch Prompt
            titles = [f"{i+1}. {r['title']}" for i, r in enumerate(results_to_process)]
            prompt_text = "\n".join(titles)
            
            if enable_translate:
                system_prompt = (
                    "You are a news summarizer. "
                    "Translate each news title into Chinese. "
                    "Provide a one-sentence summary for each item in Chinese. "
                    "Return ONLY a JSON list of strings, corresponding to the input order. "
                    "Example: ['Summary 1', 'Summary 2']"
                )
            else:
                system_prompt = (
                    "You are a news summarizer. "
                    "Provide a one-sentence summary for each item in its ORIGINAL language. "
                    "Do NOT translate. "
                    "Return ONLY a JSON list of strings, corresponding to the input order. "
                    "Example: ['Summary 1', 'Summary 2']"
                )
            
            # Call LLM
            # Note: We are sending a big batch. If too big, might fail.
            response = llm.generate(prompt_text, system_prompt=system_prompt)
            
            # Parse JSON
            # Clean potential markdown code blocks
            clean_resp = response.replace("```json", "").replace("```", "").strip()
            try:
                summaries = json.loads(clean_resp)
                if isinstance(summaries, list):
                    for i, s in enumerate(summaries):
                        if i < len(results_to_process):
                            results_to_process[i]['ai_summary'] = s
            except:
                st.warning("AI Summary JSON parse failed, showing raw output in logs.")
                print(f"AI Summary Parse Error: {response}")

        except Exception as e:
            st.error(f"AI Summary Failed: {e}")



    # 3. Logic & Results Display
    if start_btn or st.session_state.get('trigger_scan', False):
        st.session_state['trigger_scan'] = False
        
        with st.spinner(f"正在扫描 {target_name}..."):
            # Check if target_name is a Topic (has sub-sources)
            topic_sources = radar_service.get_sources_by_topic(target_name)
            
            results = []
            if topic_sources:
                # It is a Topic -> Aggregate
                progress_bar = st.progress(0)
                for i, src in enumerate(topic_sources):
                    try:
                        # Limit count per source to avoid overwhelming
                        sub_results = radar_service.scan(src, count=max(3, count // len(topic_sources))) 
                        results.extend(sub_results)
                    except Exception as e:
                        logger.error(f"Error scanning topic source {src}: {e}")
                    progress_bar.progress((i + 1) / len(topic_sources))
                progress_bar.empty()
            else:
                # Single Source Mode
                # Pass extra args for Reddit if needed
                kwargs = {}
                if target_name == "Reddit":
                    kwargs['subreddit'] = subreddit_input
                
                results = radar_service.scan(target_name, count=count, **kwargs)
            
            # Filter
            if keyword:
                results = [r for r in results if keyword.lower() in r['title'].lower()]
            
            # AI Summary Logic (Mandatory now, controlled by key presence)
            if results:
                run_ai_summary(results)
            else:
                 st.warning("未找到相关热点数据。")

            st.session_state['radar_results'] = results
            
            # Auto Logic
            if st.session_state.get('auto_radar', False) and results:
                top_pick = results[0]
                st.toast(f"🤖 [Auto] Selected: {top_pick['title']}")
                time.sleep(1)
                
                # Auto jump to Analysis
                st.session_state['analysis_url'] = top_pick['url']
                st.session_state['page'] = 'Analysis'
                st.rerun()

    # Render Results - High Density Grid
    if 'radar_results' in st.session_state and st.session_state['radar_results']:
        # Action Header
        c_r1, c_r2 = st.columns([3, 1])
        with c_r1:
            st.caption(f"Found {len(st.session_state['radar_results'])} items | Source: {target_name if target_name else 'Cache'}")
        with c_r2:
            if st.button("🔄 重新生成总结 (Regen Summary)", help="使用当前选中的模型重新生成总结"):
                 run_ai_summary(st.session_state['radar_results'])
                 st.rerun()
        
        # Grid Configuration: 4 Columns for Extreme Density
        cols = st.columns(4)
        for i, item in enumerate(st.session_state['radar_results']):
            col = cols[i % 4]
            with col:
                # Custom CSS Card for max density
                summary_html = f"<div style='font-size: 0.8em; color: #666; margin-top: 4px; line-height: 1.2; border-top: 1px dashed #eee; padding-top: 4px;'>🤖 {item.get('ai_summary', '')}</div>" if item.get('ai_summary') else ""
                
                st.markdown(f"""
                <div style="
                    border: 1px solid #ddd; 
                    border-radius: 4px; 
                    padding: 8px; 
                    margin-bottom: 8px; 
                    background-color: #f9f9f9; 
                    font-size: 0.9em;
                    height: 100%;
                ">
                    <div style="font-weight: bold; line-height: 1.2; margin-bottom: 4px;">
                        <a href="{item['url']}" target="_blank" style="text-decoration: none; color: #333;">
                            {i+1}. {item['title']}
                        </a>
                    </div>
                    <div style="font-size: 0.75em; color: #888; display: flex; justify-content: space-between;">
                        <span>{item.get('heat', '')}</span>
                        <span>{item.get('time', '').split(' ')[0]}</span>
                    </div>
                    {summary_html}
                </div>
                """, unsafe_allow_html=True)
                
                if st.button("🧠 深度分析", key=f"btn_an_{i}", use_container_width=True):
                    # Navigate to Analysis Tab
                    st.session_state['current_topic'] = item['title']
                    st.session_state['current_content_url'] = item['url']
                    st.session_state['active_tab'] = "Analysis"
                    st.rerun()
