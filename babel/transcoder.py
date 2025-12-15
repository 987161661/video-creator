import os
from openai import OpenAI
from loguru import logger

class Transcoder:
    def __init__(self, api_key=None, base_url=None, model=None):
        # 优先使用传入的参数，否则使用环境变量
        self.api_key = api_key or os.getenv("AI_API_KEY")
        self.base_url = base_url or os.getenv("AI_BASE_URL")
        self.model = model or os.getenv("AI_MODEL", "llama3")
        
        if not self.api_key:
             # Fallback or handled later
             pass

        self.client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key or "placeholder"
        )

    def transcode(self, title: str, content: str, style="tech_blogger") -> str:
        """
        将英文内容重写为中文爆款文案
        style: 
          - tech_blogger: 技术博主 (深度、专业但易懂)
          - news_flash: 快讯 (短促、震惊)
          - xiaohongshu: 小红书 (Emoji, 种草感)
        """
        logger.info(f"🧠 正在进行文化转码 (Style: {style})...")

        prompts = {
            "tech_blogger": """
                你是一个资深的中国技术专家（类似“差评君”或“机器之心”的风格），你的受众是对技术有热情但未必精通底层的开发者和极客。
                【任务】: 深度解读这篇英文技术内容。
                
                【核心原则】:
                1. **降维打击**：不要堆砌术语。遇到生僻技术名词（如 seccomp, sandbox, RAG），必须用“生活化比喻”解释清楚。
                2. **客观犀利**：不要只吹捧，要分析优劣势（Pros & Cons），甚至敢于质疑。
                3. **细节为王**：多花笔墨解释“它是怎么做到的”，展示技术细节的魅力。
                
                【文章结构】:
                1. **引爆点 (The Hook)**：用一个极客冷知识或行业痛点开场。
                2. **技术拆解 (The Deep Dive)**：
                   - 核心原理（用类比，例如“把内存比作...”）
                   - 与现有方案对比（如 vs Docker, vs 传统方法），画表格或列清单。
                3. **名词小黑板**：单独列出文中的关键术语解释。
                4. **行业启示**：这对普通开发者意味着什么？我们能用来干什么？
                
                【语气】: 专业、冷静、带一点极客的幽默感。字数要求：800字以上。
            """,
            "xiaohongshu": """
                你是一个热爱生活、脑洞大开的科技生活博主。你的受众是普通大众、学生和职场小白。
                【任务】: 把这个枯燥的技术新闻，变成一篇生动有趣的“生活启示录”或“效率神器推荐”。
                
                【核心原则】:
                1. **拒绝不说人话**：禁止出现任何专业代码或晦涩术语。如果有，必须转化成“人话”。
                2. **场景化 (Scenario)**：告诉读者，这东西在他们**真实生活**中能干什么？（例如：帮你写作业、帮你自动抢票、保护你的隐私不被偷窥）。
                3. **情绪共鸣**：多用感叹号，多表达震惊、惊喜或担忧。
                
                【文章结构】:
                1. **标题**：极具吸引力，带Emoji，制造焦虑或惊喜（如“🔥救命！我的手机正在被偷听？”或“✨这绝对是今年最强神器！”）。
                2. **故事引入**：用一个生活中的例子开始（“大家有没有遇到过这种情况...”）。
                3. **它能干什么**：列举 3 个具体的应用场景（哪怕是联想出来的）。
                4. **未来畅想**：如果这技术普及了，我们的生活会变成什么样？
                
                【语气】: 亲切、热情、像隔壁懂技术的大哥哥/大姐姐。字数要求：600字以上。多用Emoji。
            """
        }

        system_prompt = prompts.get(style, prompts["tech_blogger"])
        
        user_input = f"【原文标题】: {title}\n【原文内容】:\n{content}"

        if "placeholder" in str(self.client.api_key):
            logger.warning("⚠️ Using MOCK transcoding due to placeholder API key.")
            return f"# Mock Article: {title}\n\n> This is a generated mock article because a valid API key was not provided.\n\n## Introduction\n\nToday we are discussing **{title}**. This is a fascinating topic that has caught the attention of many developers.\n\n## Deep Dive\n\nThe content provided discusses several key aspects of technology. It's important to understand the underlying principles.\n\n## Conclusion\n\nIn conclusion, {title} represents a significant step forward. Stay tuned for more updates!"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input}
                ],
                temperature=0.7,
                timeout=60  # 增加超时时间到 60 秒
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"AI 生成失败: {e}")
            return "AI Error"

    def generate_script(self, title: str, content: str, style="xiaohongshu") -> str:
        """
        生成短视频逐字稿 (口播文案)
        特点：无Markdown符号，短句，适合朗读
        """
        logger.info(f"🎙️ 正在生成口播逐字稿 (Style: {style})...")

        system_prompt = """
        你是一个专业的短视频脚本撰写人。你的任务是根据提供的技术新闻，写一份**60秒左右的口播逐字稿**。
        
        【重要要求】:
        1. **绝对不要使用任何 Markdown 符号**（如 #, *, -, > 等）。纯文本输出。
        2. **完全口语化**：像是在跟朋友聊天，不要书面语。
        3. **短句为主**：方便观众理解，也方便AI配音。
        4. **黄金前3秒**：开头第一句必须抓住注意力（制造焦虑、抛出重磅福利、或者提问）。
        5. **结构清晰**：痛点 -> 解决方案 -> 实际演示/效果 -> 结尾互动。
        6. **结尾引导**：引导点赞或评论（例如：“想知道怎么用的，评论区告诉我”）。
        7. **语音指导 (Speech Direction)**: 
           - 为了让AI配音更自然，请在每一句或每一段情感变化时，加上语音指导前缀。
           - 格式为：`Say [style]: [Text]`
           - 可用的 style 包括：cheerfully (开心), seriously (严肃), excitedly (兴奋), calmly (冷静), mysteriously (神秘)。
           - 例如：`Say excitedly: 家人们！今天发现了一个超级厉害的神器！`
           - 确保每句话或每小段都有这样的前缀。

        【内容风格 - 小红书/抖音】:
        - 充满激情，语速适中。
        - 适当加入“家人们”、“神仙操作”、“绝绝子”等网络热词（但不要过分尴尬）。
        - 重点强调“省事”、“搞钱”、“提效”。

        输出格式示例：
        Say excitedly: 家人们！今天这个神器真的绝绝子！
        Say calmly: 以前我们处理视频都要花好几个小时。
        Say cheerfully: 现在只要一键，全部搞定！
        """

        user_input = f"【原文标题】: {title}\n【原文内容】:\n{content}"

        if "placeholder" in str(self.client.api_key):
            logger.warning("⚠️ Using MOCK script due to placeholder API key.")
            return f"Say excitedly: 家人们！今天发现了一个超级厉害的神器，名字叫 {title}。 Say cheerfully: 它真的太好用了，能帮你解决大问题！ Say calmly: 简单来说，它就是科技界的魔法棒。 Say excitedly: 我已经试过了，效果绝绝子！ Say mysteriously: 想知道更多细节吗？ Say cheerfully: 赶紧去试试吧，真的入股不亏！评论区告诉我你的想法哦！"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input}
                ],
                temperature=0.8, # 稍微高一点，更有创意
                timeout=60
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"AI 脚本生成失败: {e}")
            return ""
