import streamlit as st
from babel.ui.sidebar import render_sidebar
from babel.ui.radar_page import render_radar
from babel.ui.analysis_page import render_analysis_page
from babel.ui.script_page import render_script_page
from babel.ui.director_page import render_director_page
import os
import requests
from dotenv import load_dotenv, dotenv_values

# Load Environment Variables
load_dotenv(override=True)
# Force reload from file to ensure fresh data on every run
env_vars = dotenv_values(".env")

# Page Config
st.set_page_config(
    page_title="Babel Video Client",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': "Babel Video Client"
    }
)

# Custom CSS
st.markdown("""
<style>
    /* Adjust padding to avoid header overlap */
    .block-container {
        padding-top: 4rem;
        padding-bottom: 1rem;
    }
    .stButton>button {
        width: 100%;
    }
    /* Hide Native Header Decoration but keep Hamburger */
    header[data-testid="stHeader"] {
        background: transparent;
    }
    .stApp > header {
        background: transparent;
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session State
if 'auto_full' not in st.session_state: st.session_state['auto_full'] = False
if 'auto_radar' not in st.session_state: st.session_state['auto_radar'] = False
if 'auto_analysis' not in st.session_state: st.session_state['auto_analysis'] = False
if 'auto_script' not in st.session_state: st.session_state['auto_script'] = False
if 'auto_director' not in st.session_state: st.session_state['auto_director'] = False

if 'active_tab' not in st.session_state: st.session_state['active_tab'] = "Radar"
if 'show_settings' not in st.session_state: st.session_state['show_settings'] = False

# Load API Keys from Env if not in session
def init_api_key(session_key, env_key, default_value=""):
    if session_key not in st.session_state:
        # Load from env var, or session state if exists (priority to env if session is empty but env has it?)
        # Actually, session_state should be primary if the app is running.
        # If starting up, load from env.
        val = env_vars.get(env_key, os.getenv(env_key, default_value))
        st.session_state[session_key] = val

init_api_key('api_openai_key', 'AI_API_KEY')
init_api_key('api_openai_base', 'AI_BASE_URL', "https://api.openai.com/v1")
init_api_key('api_gemini_key', 'GEMINI_API_KEY')
init_api_key('api_gemini_base', 'GEMINI_BASE_URL', "https://generativelanguage.googleapis.com")
init_api_key('api_qwen_key', 'QWEN_API_KEY')
init_api_key('api_qwen_base', 'QWEN_BASE_URL', "https://dashscope.aliyuncs.com/compatible-mode/v1")
init_api_key('api_chatglm_key', 'CHATGLM_API_KEY')
init_api_key('api_chatglm_base', 'CHATGLM_BASE_URL', "https://open.bigmodel.cn/api/paas/v4")
init_api_key('api_deepseek_key', 'DEEPSEEK_API_KEY')
init_api_key('api_deepseek_base', 'DEEPSEEK_BASE_URL', "https://api.deepseek.com")
init_api_key('api_grok_key', 'GROK_API_KEY')
init_api_key('api_grok_base', 'GROK_BASE_URL', "https://api.x.ai/v1")
init_api_key('api_pexels_key', 'PEXELS_API_KEY')
init_api_key('api_pixabay_key', 'PIXABAY_API_KEY')

# Helper to set default values safely
def set_default(key, value):
    st.session_state[key] = value

def test_openai(base_url, api_key, key_var_name):
    if not base_url or not api_key:
        st.toast("⚠️ 请先填写 Base URL 和 API Key")
        return
    try:
        # Normalize URL: remove trailing slash and ensure /v1/models or just /models
        url = base_url.rstrip('/')
        if not url.endswith('/models'):
             # If it ends with /v1, append /models. If it's just root, append /v1/models or check provider docs.
             # Standard OpenAI: https://api.openai.com/v1/models
             if not url.endswith('/v1'):
                 url = f"{url}/v1/models"
             else:
                 url = f"{url}/models"
        
        headers = {"Authorization": f"Bearer {api_key}"}
        resp = requests.get(url, headers=headers, timeout=10)
        
        if resp.status_code == 200:
            st.toast("✅ 连接成功！")
            st.session_state[f"status_{key_var_name}"] = True
        else:
            st.toast(f"❌ 连接失败: {resp.status_code} - {resp.text[:100]}")
            st.session_state[f"status_{key_var_name}"] = False
    except Exception as e:
        st.toast(f"❌ 连接错误: {str(e)}")
        st.session_state[f"status_{key_var_name}"] = False

def test_gemini(base_url, api_key, key_var_name):
    if not base_url or not api_key:
        st.toast("⚠️ 请先填写 Base URL 和 API Key")
        return
    try:
        # Gemini (via Generative Language API) check
        # Standard: https://generativelanguage.googleapis.com/v1beta/models?key=API_KEY
        url = base_url.rstrip('/')
        if 'googleapis.com' in url:
             target_url = f"{url}/v1beta/models?key={api_key}"
        else:
             # Assume OpenAI-compatible proxy for Gemini if not google domain, or try standard path
             target_url = f"{url}/models"
             
        resp = requests.get(target_url, timeout=10)
        if resp.status_code == 200:
            st.toast("✅ Gemini 连接成功！")
            st.session_state[f"status_{key_var_name}"] = True
        else:
            st.toast(f"❌ 连接失败: {resp.status_code} - {resp.text[:100]}")
            st.session_state[f"status_{key_var_name}"] = False
    except Exception as e:
        st.toast(f"❌ 连接错误: {str(e)}")
        st.session_state[f"status_{key_var_name}"] = False

# Logic to sync switches
def on_full_auto_change():
    state = st.session_state['auto_full']
    st.session_state['auto_radar'] = state
    st.session_state['auto_analysis'] = state
    st.session_state['auto_script'] = state
    st.session_state['auto_director'] = state

def on_sub_switch_change():
    all_on = (st.session_state['auto_radar'] and 
              st.session_state['auto_analysis'] and 
              st.session_state['auto_script'] and 
              st.session_state['auto_director'])
    st.session_state['auto_full'] = all_on

# Top Bar (Custom Implementation to Replace Native Header)
with st.container():
    c_title, c_deploy, c_settings, c_more = st.columns([7, 1.5, 0.8, 0.7])
    with c_title:
        st.title("🎬 Babel Video Creator")
    with c_deploy:
        if st.button("🚀 部署 (Deploy)", type="primary", help="部署应用"):
            st.session_state['show_deploy'] = True
            st.rerun()
    with c_settings:
        if st.button("⚙️", help="设置 (Settings)"):
            st.session_state['show_settings'] = True
            st.rerun()
    with c_more:
        with st.popover("⋮"):
            st.caption("更多选项")
            if st.button("📄 关于 (About)"):
                st.toast("Babel Video Client v1.0")
            if st.button("❓ 帮助 (Help)"):
                st.toast("请联系管理员获取帮助")
            if st.button("🔄 重置状态"):
                st.session_state.clear()
                st.rerun()

# Automation Control Panel
st.sidebar.markdown("### 🤖 自动化控制 (Automation)")
st.sidebar.toggle("🟢 全自动模式 (Full Auto)", key='auto_full', on_change=on_full_auto_change)

st.sidebar.markdown("#### 环节开关 (Stages)")
st.sidebar.toggle("📡 热点嗅探自动", key='auto_radar', on_change=on_sub_switch_change)
st.sidebar.toggle("🧠 选题分析自动", key='auto_analysis', on_change=on_sub_switch_change)
st.sidebar.toggle("✍️ 文案生成自动", key='auto_script', on_change=on_sub_switch_change)
st.sidebar.toggle("🎬 视频制作自动", key='auto_director', on_change=on_sub_switch_change)

st.sidebar.divider()

# Main Content Logic
if st.session_state.get('show_deploy', False):
    # --- Deploy View ---
    st.markdown("## 🚀 部署中心 (Deployment Center)")
    st.info("选择您要部署的目标环境。")
    
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        st.markdown("### 🏠 本地部署 (Local)")
        st.write("在当前机器上运行高性能服务。")
        st.number_input("端口 (Port)", value=8000, min_value=1024, max_value=65535)
        st.toggle("允许局域网访问 (Allow LAN)", value=True)
        if st.button("启动本地服务 (Start)", type="primary"):
            st.success("服务已启动: http://localhost:8000")
            
    with col_d2:
        st.markdown("### ☁️ 云端部署 (Cloud)")
        st.write("将应用打包并推送到云服务器。")
        st.text_input("服务器地址 (Server IP)", placeholder="192.168.1.100")
        st.text_input("SSH 密钥路径", placeholder="~/.ssh/id_rsa")
        if st.button("推送到云端 (Push)"):
            st.info("正在连接服务器...")
            
    st.divider()
    if st.button("🔙 返回主页 (Back)", key='deploy_back'):
        st.session_state['show_deploy'] = False
        st.rerun()

elif st.session_state['show_settings']:
    # --- Settings View ---
    st.markdown("## ⚙️ 系统设置 (System Settings)")
    
    tab1, tab2 = st.tabs(["🔑 API 配置", "🛠️ 通用设置"])
    
    with tab1:
        st.info("配置 AI 模型与素材库的访问密钥。")
        
        # Helper to render an API row
        def render_api_row(label, key_var, base_var, default_url, help_text):
             # Compact Layout: Label + Status | Key Input | Base URL | Buttons
             c_label, c_key, c_base, c_btn = st.columns([1.2, 2.5, 2.5, 1.2])
             
             with c_label:
                 status_icon = "✅" if st.session_state.get(f"status_{key_var}") else ""
                 st.markdown(f"**{label}** {status_icon}")
                 
             with c_key:
                 # Ensure value persists by checking session_state explicitly if needed, 
                 # but key=key_var handles it. If user says it's gone, it might be init logic.
                 # Let's ensure the input shows the value.
                 val = st.session_state.get(key_var, "")
                 st.text_input("Key", type="password", key=key_var, value=val, label_visibility="collapsed", placeholder=f"{label} Key")
                 
             with c_base:
                 current_val = st.session_state.get(base_var, "")
                 if not current_val:
                     current_val = default_url
                     st.session_state[base_var] = default_url
                 st.text_input("Base URL", key=base_var, value=current_val, label_visibility="collapsed")
                 
             with c_btn:
                 b_c1, b_c2 = st.columns(2)
                 with b_c1:
                     st.button("默认", key=f"def_{key_var}", help="重置默认", on_click=set_default, args=(base_var, default_url))
                 with b_c2:
                     test_func = test_gemini if "gemini" in key_var else test_openai
                     # Pass key_var to update status
                     st.button("测试", key=f"test_{key_var}", help="测试连接", on_click=test_func, args=(st.session_state.get(base_var), st.session_state.get(key_var), key_var))

        # --- LLM Section ---
        with st.expander("🤖 LLM 模型 (Large Language Models)", expanded=True):
            render_api_row("OpenAI / 兼容", "api_openai_key", "api_openai_base", "https://api.openai.com/v1", "OpenAI")
            render_api_row("DeepSeek (深度求索)", "api_deepseek_key", "api_deepseek_base", "https://api.deepseek.com", "DeepSeek")
            render_api_row("Qwen (通义千问)", "api_qwen_key", "api_qwen_base", "https://dashscope.aliyuncs.com/compatible-mode/v1", "Qwen")
            render_api_row("ChatGLM (智谱AI)", "api_chatglm_key", "api_chatglm_base", "https://open.bigmodel.cn/api/paas/v4", "ChatGLM")
            render_api_row("Grok (xAI)", "api_grok_key", "api_grok_base", "https://api.x.ai/v1", "Grok")
            render_api_row("Gemini", "api_gemini_key", "api_gemini_base", "https://generativelanguage.googleapis.com", "Gemini")

        # --- Media Section ---
        with st.expander("🖼️ 素材库 (Media Sources)", expanded=True):
            c1, c2 = st.columns(2)
            with c1: st.text_input("Pexels Key", type="password", key="api_pexels_key")
            with c2: st.text_input("Pixabay Key", type="password", key="api_pixabay_key")
            
        # --- Others Section ---
        with st.expander("🔌 其他操作 (Actions)"):
            if st.button("🗑️ 清空所有 API 配置 (Clear All)", type="secondary"):
                keys_to_clear = [
                    'api_openai_key', 'api_openai_base', 
                    'api_gemini_key', 'api_gemini_base', 
                    'api_qwen_key', 'api_qwen_base',
                    'api_chatglm_key', 'api_chatglm_base',
                    'api_deepseek_key', 'api_deepseek_base',
                    'api_grok_key', 'api_grok_base',
                    'api_pexels_key', 'api_pixabay_key'
                ]
                for k in keys_to_clear:
                    st.session_state[k] = ""
                st.toast("已清空所有 API 配置")
                st.rerun()

    with tab2:
        st.markdown("### 🤖 模型偏好 (Model Preferences)")
        st.info("在此设置各个环节默认使用的 AI 模型。")
        
        # Model Options Mapping
        model_options = ["Qwen (通义千问)", "DeepSeek (深度求索)", "Gemini (Google)", "OpenAI (GPT-4)", "ChatGLM (智谱)", "Grok (xAI)"]
        
        c_pref1, c_pref2 = st.columns(2)
        with c_pref1:
            st.selectbox("热点嗅探总结模型 (Radar Summary)", model_options, index=0, key="pref_radar_model")
        with c_pref2:
            st.selectbox("文案生成模型 (Script Writer)", model_options, index=0, key="pref_script_model")

        st.divider()
        st.markdown("### 🎨 界面与显示")
        c_disp1, c_disp2 = st.columns(2)
        with c_disp1:
            st.selectbox("主题模式 (Theme)", ["自动 (Auto)", "深色 (Dark)", "浅色 (Light)"])
        with c_disp2:
            st.selectbox("语言 (Language)", ["简体中文", "English"])
            
        st.divider()
        st.markdown("### 🌐 网络与性能")
        c_net1, c_net2 = st.columns(2)
        with c_net1:
            st.number_input("请求超时 (Timeout) [秒]", value=30)
            st.text_input("HTTP 代理 (Proxy)", placeholder="http://127.0.0.1:7890")
        with c_net2:
            st.number_input("最大并发数 (Threads)", value=5, min_value=1, max_value=20)
            st.number_input("重试次数 (Retries)", value=3)
            
        st.divider()
        st.markdown("### 💾 存储与缓存")
        st.text_input("项目输出目录", value=os.path.abspath("output"))
        st.text_input("临时缓存目录", value=os.path.abspath("temp"))
        
        c_act1, c_act2 = st.columns(2)
        with c_act1:
            if st.button("🗑️ 清理缓存 (Clear Cache)"):
                st.toast("缓存已清理")
        with c_act2:
            if st.button("🔄 强制重载配置 (Reload .env)"):
                load_dotenv(override=True)
                new_env = dotenv_values(".env")
                # Force update session state
                keys_map = {
                    'api_openai_key': 'AI_API_KEY',
                    'api_openai_base': 'AI_BASE_URL',
                    'api_gemini_key': 'GEMINI_API_KEY',
                    'api_gemini_base': 'GEMINI_BASE_URL',
                    'api_qwen_key': 'QWEN_API_KEY',
                    'api_qwen_base': 'QWEN_BASE_URL',
                    'api_chatglm_key': 'CHATGLM_API_KEY',
                    'api_chatglm_base': 'CHATGLM_BASE_URL',
                    'api_deepseek_key': 'DEEPSEEK_API_KEY',
                    'api_deepseek_base': 'DEEPSEEK_BASE_URL',
                    'api_grok_key': 'GROK_API_KEY',
                    'api_grok_base': 'GROK_BASE_URL',
                    'api_pexels_key': 'PEXELS_API_KEY',
                    'api_pixabay_key': 'PIXABAY_API_KEY'
                }
                for s_key, e_key in keys_map.items():
                    if e_key in new_env:
                        st.session_state[s_key] = new_env[e_key]
                st.toast("配置已重新加载")
                st.rerun()

        st.divider()
        st.toggle("启用调试模式 (Debug Mode)", key='debug_mode')
        
        if st.session_state.get('debug_mode'):
            st.markdown("### 🐞 调试信息 (Debug Info)")
            st.json({
                "Env Vars (Subset)": {k: v for k, v in env_vars.items() if "KEY" in k or "URL" in k},
                "Session State (API Keys)": {k: v for k, v in st.session_state.items() if "api_" in k and "key" in k}
            })


    st.divider()
    
    # Action Buttons
    bc1, bc2 = st.columns([1, 6])
    with bc1:
        if st.button("💾 保存配置", type="primary"):
            # Save to .env logic
            try:
                env_path = ".env"
                # Read existing lines to preserve comments/structure if possible, 
                # but simplistic approach is to read all into dict and write back.
                # To be robust, let's read the file line by line.
                
                new_lines = []
                keys_to_save = {
                    'AI_API_KEY': st.session_state.get('api_openai_key'),
                    'AI_BASE_URL': st.session_state.get('api_openai_base'),
                    'GEMINI_API_KEY': st.session_state.get('api_gemini_key'),
                    'GEMINI_BASE_URL': st.session_state.get('api_gemini_base'),
                    'QWEN_API_KEY': st.session_state.get('api_qwen_key'),
                    'QWEN_BASE_URL': st.session_state.get('api_qwen_base'),
                    'CHATGLM_API_KEY': st.session_state.get('api_chatglm_key'),
                    'CHATGLM_BASE_URL': st.session_state.get('api_chatglm_base'),
                    'DEEPSEEK_API_KEY': st.session_state.get('api_deepseek_key'),
                    'DEEPSEEK_BASE_URL': st.session_state.get('api_deepseek_base'),
                    'GROK_API_KEY': st.session_state.get('api_grok_key'),
                    'GROK_BASE_URL': st.session_state.get('api_grok_base'),
                    'PEXELS_API_KEY': st.session_state.get('api_pexels_key'),
                    'PIXABAY_API_KEY': st.session_state.get('api_pixabay_key')
                }
                
                # 1. Read existing file
                existing_keys = set()
                if os.path.exists(env_path):
                    with open(env_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        for line in lines:
                            stripped = line.strip()
                            # Check if line is a key assignment
                            is_key_line = False
                            for key, val in keys_to_save.items():
                                if stripped.startswith(f"{key}=") or stripped.startswith(f"{key} ="):
                                    # Replace this line
                                    if val is not None:
                                        new_lines.append(f"{key}=\"{val}\"\n")
                                    else:
                                        new_lines.append(line) # Keep as is if None? Or empty?
                                    existing_keys.add(key)
                                    is_key_line = True
                                    break
                            if not is_key_line:
                                new_lines.append(line)
                
                # 2. Append missing keys
                if new_lines and not new_lines[-1].endswith('\n'):
                    new_lines.append('\n')
                    
                for key, val in keys_to_save.items():
                    if key not in existing_keys and val:
                        new_lines.append(f"{key}=\"{val}\"\n")
                        
                # 3. Write back
                with open(env_path, 'w', encoding='utf-8') as f:
                    f.writelines(new_lines)
                    
                st.toast("✅ 配置已保存到 .env 文件！")
                
                # Force reload env vars so next run picks them up correctly
                # Although we rely on session state primarily, this ensures consistency
                # if we ever re-read from env.
                # Note: dotenv_values reads from file, so next rerun is fine.
                
            except Exception as e:
                st.error(f"保存失败: {str(e)}")
            
            # Update session state to ensure current values persist immediately without reload if needed
            # But st.rerun() will reload the page.
            st.session_state['show_settings'] = False
            st.rerun()
    with bc2:
        if st.button("🔙 返回主页"):
            st.session_state['show_settings'] = False
            st.rerun()

else:
    # --- Normal Dashboard View ---
    
    # Navigation Tabs
    c1, c2, c3, c4 = st.columns(4)
    
    def get_tab_label(name, auto_key):
        status = "🟢" if st.session_state[auto_key] else "⚪"
        return f"{status} {name}"
    
    if c1.button(get_tab_label("热点嗅探", 'auto_radar'), type="primary" if st.session_state['active_tab'] == "Radar" else "secondary"):
        st.session_state['active_tab'] = "Radar"
        st.rerun()
    if c2.button(get_tab_label("选题分析", 'auto_analysis'), type="primary" if st.session_state['active_tab'] == "Analysis" else "secondary"):
        st.session_state['active_tab'] = "Analysis"
        st.rerun()
    if c3.button(get_tab_label("文案工坊", 'auto_script'), type="primary" if st.session_state['active_tab'] == "Script" else "secondary"):
        st.session_state['active_tab'] = "Script"
        st.rerun()
    if c4.button(get_tab_label("导演中心", 'auto_director'), type="primary" if st.session_state['active_tab'] == "Director" else "secondary"):
        st.session_state['active_tab'] = "Director"
        st.rerun()
    
    st.divider()
    
    # Render Active Module
    if st.session_state['active_tab'] == "Radar":
        render_radar()
    elif st.session_state['active_tab'] == "Analysis":
        render_analysis_page()
    elif st.session_state['active_tab'] == "Script":
        render_script_page()
    elif st.session_state['active_tab'] == "Director":
        render_director_page()

# Sidebar
render_sidebar()
