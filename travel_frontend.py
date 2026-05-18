import streamlit as st
import requests
import json
import time
from streamlit_option_menu import option_menu

from travel_config import TRAVEL_BACKEND_URL
from travel_frontend_styles import (
    TRAVEL_ADVISOR_CHAT_HEIGHT,
    TRAVEL_ADVISOR_CHAT_KEY,
    build_sidebar_profile_card,
    build_travel_advisor_scroll_css,
)

# 页面设置
st.set_page_config(
    page_title="AI 智能旅行助手",
    page_icon="✈️",
    layout="wide"
)

# 后端API配置
BACKEND_URL = TRAVEL_BACKEND_URL
REQUEST_TIMEOUT = 180

# 初始化会话状态
if 'user_ctx' not in st.session_state:
    st.session_state.user_ctx = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'selected_tab' not in st.session_state:
    st.session_state.selected_tab = "AI旅行顾问"


def get_error_detail(response):
    try:
        payload = response.json()
        if isinstance(payload, dict):
            return payload.get("detail", response.text)
    except Exception:
        pass
    return response.text


def upload_user_guide(uploaded_file, title, category, access_level):
    return requests.post(
        f"{BACKEND_URL}/upload-document",
        data={
            "user_ctx": json.dumps(st.session_state.user_ctx, ensure_ascii=False),
            "title": title,
            "category": category,
            "access_level": access_level
        },
        files={
            "file": (
                uploaded_file.name,
                uploaded_file.getvalue(),
                uploaded_file.type or "application/octet-stream"
            )
        },
        timeout=120
    )


def format_source_type(sources):
    if not sources:
        return "模型通用知识（未引用知识库）"

    tools = {source.get("tool") for source in sources}
    if "uploaded_guide_retrieval" in tools:
        return "已引用上传攻略"
    if "web_search" in tools:
        return "攻略库检索"
    if "get_realtime_weather" in tools:
        return "实时天气"
    if "sql_db_query" in tools:
        return "结构化数据"
    return "多源信息"


def render_source_details(sources):
    if not sources:
        return

    with st.expander("查看参考详情"):
        for index, source in enumerate(sources, start=1):
            tool_name = source.get("tool", "未知")
            title = source.get("title")
            source_file = source.get("source")
            st.markdown(f"**来源 {index}**: {tool_name}")
            if title or source_file:
                st.caption(f"{title or '未命名攻略'} | {source_file or '知识库'}")

            result = source.get("result")
            if result:
                try:
                    st.json(json.loads(result))
                except Exception:
                    st.text(result)


# --- 登录页面 ---
def login_page():
    st.title("🌍 AI 智能旅行助手登录")
    st.markdown("### 开启您的专属旅程")

    with st.form("login_form"):
        col1, col2 = st.columns(2)
        with col1:
            # 模拟用户ID和密码
            user_id = st.text_input("用户ID", value="traveler")
            password = st.text_input("密码", type="password", value="123456")
        with col2:
            # 模拟用户偏好和会员等级
            preference = st.selectbox("旅行偏好", ["人文历史", "自然风光", "美食购物", "休闲度假", "极限探险"], index=1)
            level = st.selectbox("APP等级", ["普通游客", "VIP会员"], index=0)



        submitted = st.form_submit_button("登录")
        if submitted:
            if user_id and password:
                # 构建用户上下文
                st.session_state.user_ctx = {
                    "user_id": user_id,
                    "preference": preference,
                    "level": level
                }
                st.session_state.chat_history = []
                st.success(f"欢迎回来，{level} {user_id}！正在跳转...")
                time.sleep(1)
                st.rerun()
            else:
                st.error("请输入用户ID和密码")


# --- 1. AI旅行顾问 (聊天) ---
def travel_advisor():
    st.header("🤖 AI 旅行顾问")
    st.caption("您可以询问：目的地推荐、天气、签证政策、当地习俗等")
    st.markdown(
        build_travel_advisor_scroll_css(TRAVEL_ADVISOR_CHAT_KEY),
        unsafe_allow_html=True,
    )

    # 显示用户上下文
    with st.expander("当前旅行档案"):
        col1, col2 = st.columns(2)
        col1.metric("偏好", st.session_state.user_ctx['preference'])
        col2.metric("APP等级", st.session_state.user_ctx['level'])

    # 聊天历史显示
    chat_container = st.container(
        height=TRAVEL_ADVISOR_CHAT_HEIGHT,
        key=TRAVEL_ADVISOR_CHAT_KEY,
    )
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                with st.chat_message("user", avatar="🎒"):
                    st.markdown(msg["content"])
            else:
                with st.chat_message("assistant", avatar="✈️"):
                    # 来源标识
                    sources = msg.get("source_data", [])
                    st.caption(f"信息来源: {format_source_type(sources)}")
                    st.markdown(msg["content"])
                    render_source_details(sources)

    # 用户输入
    user_input = st.chat_input("例如：我想去北京旅游，帮我推荐几个游玩的景点...")

    if user_input:
        # 记录用户输入
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        with chat_container:
            with st.chat_message("user", avatar="🎒"):
                st.markdown(user_input)

        # 调用后端API
        with st.spinner("正在智能生成中..."):
            try:
                # 模拟后端请求结构
                response = requests.post(
                    f"{BACKEND_URL}/chat-travel",
                    json={
                        "question": user_input,
                        "user_ctx": st.session_state.user_ctx
                    },
                    timeout=REQUEST_TIMEOUT
                )

                if response.status_code == 200:
                    result = response.json()
                    answer = result["answer"]
                    sources = result.get("source_data", [])

                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": answer,
                        "source_data": sources
                    })

                    with chat_container:
                        with st.chat_message("assistant", avatar="✈️"):
                            st.caption(f"信息来源: {format_source_type(sources)}")
                            st.markdown(answer)
                            render_source_details(sources)
                else:
                    error_msg = f"服务调用失败 ({response.status_code})：{get_error_detail(response)}"
                    st.error(error_msg)
            except requests.exceptions.Timeout:
                error_msg = (
                    f"请求超时：后端已连接，但 AI 生成超过 {REQUEST_TIMEOUT} 秒。"
                    "请稍后重试，或缩短问题后再次发送。"
                )
                st.session_state.chat_history.append({"role": "assistant", "content": error_msg, "source_data": []})
                with chat_container:
                    with st.chat_message("assistant", avatar="✈️"):
                        st.error(error_msg)
            except requests.exceptions.ConnectionError:
                error_msg = "无法连接后端：请确认 run_demo.py 启动的 FastAPI 后端仍在运行。"
                st.session_state.chat_history.append({"role": "assistant", "content": error_msg, "source_data": []})
                with chat_container:
                    with st.chat_message("assistant", avatar="✈️"):
                        st.error(error_msg)
            except Exception as e:
                error_msg = f"请求失败：{str(e)}"
                st.session_state.chat_history.append({"role": "assistant", "content": error_msg, "source_data": []})
                with chat_container:
                    with st.chat_message("assistant", avatar="✈️"):
                        st.error(error_msg)





# --- 2. 景点查询 (升级为全网AI百科检索 ) ---
def spot_search():
    st.header("🏞️ 景点百科查询")
    st.info("基于AI大模型，支持查询全国乃至全球各大景点的详细信息")

    with st.form("spot_form"):
        col1, col2 = st.columns([3, 1])
        with col1:
            spot_name = st.text_input("景点名称", placeholder="例如：九寨沟 / 布达拉宫 / 泰山")
        with col2:
            st.text("")
            st.text("")
            submit = st.form_submit_button("智能检索")

    if submit:
        if not spot_name:
            st.warning("请输入您想查询的景点名称！")
            return

        with st.spinner(f"正在全网知识库中为您检索【{spot_name}】的详细信息..."):
            try:
                # 核心魔法：使用 Prompt Engineering 让大模型输出固定格式的景点信息
                prompt = f"""  
                请作为专业的旅游百科助手，详细介绍一下景点【{spot_name}】。  
                请不要调用工具，直接利用你的百科知识回答。  
                请严格使用以下Markdown格式进行输出（如果没有准确数据请合理估算或说明）：  
                ### 📍 景点简介  
                (在此处输出大约150字左右的核心介绍，说明其地位和最大特色)  

                ### ℹ️ 实用信息  
                * **🌍 地理位置**：(省份、城市及具体位置)  
                * **⏰ 开放时间**：(常规开放时间，如 08:00 - 17:30)  
                * **⏳ 建议游玩**：(建议停留的时长，如 半天、1天)  
                * **🎫 门票参考**：(常规票价范围，说明旺季/淡季)  

                ### ✨ 核心看点  
                (列出3-4个该景点最核心、最值得体验的看点或区域，带上Emoji)  
                """

                # 调用后端的 AI 对话接口获取文本资料
                response = requests.post(
                    f"{BACKEND_URL}/chat-travel",
                    json={
                        "question": prompt,
                        "user_ctx": st.session_state.user_ctx
                    },
                    timeout=REQUEST_TIMEOUT
                )

                if response.status_code == 200:
                    result = response.json()
                    st.success(f"成功获取【{spot_name}】的资料！")


                    # 显示大模型生成的结构化景点信息
                    st.markdown(result["answer"])

                else:
                    st.error(f"查询失败，后端返回错误：{get_error_detail(response)}")

            except Exception as e:
                # 后端未启动时的演示效果（去图片版）
                st.warning("⚠️ 无法连接后端大模型，以下为演示模式：")
                st.markdown(f"""  
                ### 📍 景点简介  
                【{spot_name}】是中国非常著名的旅游胜地，以其独特的自然风光和深厚的人文底蕴吸引着成千上万的游客。是不可错过的打卡地。  

                ### ℹ️ 实用信息  
                * **🌍 地理位置**：中国境内  
                * **⏰ 开放时间**：全年 08:30 - 17:30  
                * **⏳ 建议游玩**：半天 - 1天  
                * **🎫 门票参考**：旺季约 120 元，淡季约 80 元  

                ### ✨ 核心看点  
                * 🏔️ **绝美自然景观**：极具特色的地形地貌与生态环境。  
                * 🏯 **深厚人文底蕴**：保存完好的历史遗迹。  
                * 🍜 **周边地道美食**：景区外的特色美食街。  
                """)





# --- 3. 行程规划  ---
def trip_planner():
    st.header("📅 智能行程规划")
    st.info("输入条件，为您生成个性化路书")

    with st.form("plan_form"):
        col1, col2 = st.columns(2)
        with col1:
            dest = st.text_input("目的地", placeholder="例如：云南大理")
            days = st.number_input("游玩天数", min_value=1, max_value=15, value=3)
        with col2:
            budget = st.selectbox("预算范围", ["经济穷游", "舒适标准", "豪华奢享"])
            theme = st.multiselect("包含主题", ["网红打卡", "历史古迹", "亲子游乐", "户外徒步", "地道美食", "休闲度假"],
                                   default=["网红打卡"])

        submit = st.form_submit_button("生成行程")

    if submit:
        if not dest:
            st.error("请输入目的地！")
            return

        # 1. 构造各种个性化提示词
        theme_str = "、".join(theme) if theme else "综合体验"
        prompt = (
            f"请为我规划一份去【{dest}】的【{days}天】旅行行程。\n"
            f"预算水平：{budget}。\n"
            f"旅行主题侧重：{theme_str}。\n"
            f"要求：\n"
            f"1. 按天列出行程，每天包含上午、午餐、下午、晚餐/晚上四个部分。\n"
            f"2. 推荐具体的景点名称和特色餐厅。\n"
            f"3. 结合当地实际地理位置，路线要合理，不要绕路。\n"
            f"4. 针对{budget}预算给出相应的交通和住宿建议。"
        )

        # 2. 调用后端 API
        with st.spinner(f"正在疯狂检索攻略，为您定制 {dest} 之旅..."):
            try:
                # 复用 /chat-travel 接口，因为它连接了 LLM Agent
                response = requests.post(
                    f"{BACKEND_URL}/chat-travel",
                    json={
                        "question": prompt,
                        "user_ctx": st.session_state.user_ctx
                    },
                    timeout=REQUEST_TIMEOUT
                )

                if response.status_code == 200:
                    result = response.json()
                    answer = result["answer"]

                    st.success("行程规划完成！")
                    st.divider()

                    # 3. 显示结果
                    st.markdown(f"### 🗺️ {dest} {days}天{budget}定制路书")
                    st.markdown(answer)

                    # 如果有参考来源，也可以显示
                    sources = result.get("source_data", [])
                    if sources:
                        with st.expander("参考攻略来源"):
                            st.write(sources)

                else:
                    st.error(f"规划服务失败 ({response.status_code})：{get_error_detail(response)}")
            except Exception as e:
                # 如果后端未启动，显示一个演示的动态结果
                st.warning("⚠️ 无法连接后端，以下为演示模式生成结果：")
                st.markdown(f"**基于您的需求：去{dest}玩{days}天，主打{theme_str}**")
                st.markdown("""
                > *注意：请确保后端服务 (http://127.0.0.1:8000) 已启动以获取真实AI生成结果。*

                **Day 1: 抵达与初探**
                *   上午: 抵达{dest}机场/车站，入住市中心酒店。
                *   午餐: 步行至老街品尝当地特色小吃。
                *   下午: 游览地标性建筑，打卡拍照。
                *   晚上: 逛夜市，体验热闹氛围。
                """.format(dest=dest))
                st.error(f"详细错误信息: {str(e)}")


# --- 4. 攻略游记  ---
def travel_guides():
    st.header("📚 攻略游记库")
    st.info("精选热门官方指南与达人深度游记，适合快速查看路线、避坑提醒和实用贴士。")

    # 定义详细的文档内容数据
    guides = [
        {
            "id": "G001",
            "title": "川西自驾，这一篇就够了",
            "type": "达人游记",
            "hot": "🌟",
            "description": "一条绝美的川西小环线，雪山、草原、海子一次看个够。",
            "content": """
### 🏔️ 川西小环线自驾路书

**🚗 路线规划 (3-5天)**
*   **Day 1**: 成都 -> 雅安 -> 康定 -> 折多山 -> 新都桥 (摄影家的天堂)
*   **Day 2**: 新都桥 -> 塔公草原 -> 墨石公园 (异域星球大片) -> 色达/丹巴
*   **Day 3**: 丹巴 -> 四姑娘山 (双桥沟最轻松) -> 巴朗山 -> 成都

**⚠️ 核心注意事项**
1.  **高原反应**：
    *   新都桥海拔约3300m，塔公草原约3700m。
    *   出发前一周可服用红景天，行程中携带葡萄糖和氧气瓶。
    *   头痛不要剧烈运动，第一晚不要洗澡。
2.  **路况与车型**：
    *   路况整体不错，轿车也能走，但SUV视野更好。
    *   折多山路段常有大雾或积雪，冬季需备防滑链。
3.  **必备装备**：
    *   衣物：冲锋衣、羽绒服（早晚温差极大）、墨镜、防晒霜。
    *   食品：自热火锅、巧克力、能量棒、大量饮用水。

**📸 摄影机位**
*   **鱼子西**：360度观景平台，可同时看到雅拉雪山和贡嘎雪山，日落金山绝美！
*   **斯丁措**：就在机场旁边，很多网红彩虹路，拍雪山倒影一绝。
            """
        },
        {
            "id": "G002",
            "title": "泰国曼谷夜市避坑大全",
            "type": "避坑指南",
            "hot": "⚠️",
            "description": "曼谷夜市虽然好玩，但陷阱也不少，看完这篇帮你省钱省心。",
            "content": """
### 🇹🇭 曼谷夜市生存法则

**🔴 避坑红榜 (千万小心)**
1.  **不要在夜市门口坐突突车 (Tuk-tuk)**：
    *   起步价漫天要价，专坑游客。一定要用 **Grab** 或 **Bolt** 软件叫车。
2.  **水果切件看清楚价格**：
    *   很多摊位标价不清，切完才告诉你是一两的价格，不是一份。
3.  **假货重灾区**：
    *   名牌包、手表大多是高仿，质量堪忧，看看就好，别当真买。

**🟢 推荐打卡 (值得去)**
1.  **Jodd Fairs (乔德夜市)**：
    *   也就是原来的火车夜市，现在的顶流。
    *   **必吃**：火山排骨（酸辣开胃）、水果西施冰沙。
    *   **提示**：人非常多，注意保管好财物。
2.  **Asiatique (摩天轮夜市)**：
    *   环境比较高档，适合情侣约会，可以在河边吹风，坐摩天轮看夜景。
    *   餐饮价格稍贵，但卫生条件好。
3.  **唐人街 (Chinatown)**：
    *   晚上摇身一变成为大排档一条街，海鲜非常新鲜，燕窝鱼翅平价。

**💰 省钱小技巧**
*   砍价！砍价！砍价！一般按开价的 5-6 折去砍。
*   随身准备零钱，很多小摊找不开大额钞票。
            """
        },
        {
            "id": "G003",
            "title": "巴黎与伦敦：双城记完美路线",
            "type": "官方指南",
            "hot": "🔥",
            "description": "一次旅行打卡两个首都，从浪漫铁塔到英伦风情，欧洲经典入门首选。",
            "content": """
### 🇪🇺 巴黎 & 伦敦 7日精华游

**🇫🇷 第一站：巴黎 (Paris) - 浪漫之都 (3天)**
*   **必去景点**：
.  **卢浮宫**：世界四大博物馆之首，必看《蒙娜丽莎》和《断臂维纳斯》。建议提前官网预约时段。
.  **埃菲尔铁塔**：推荐在战神广场草坪野餐拍照，或登上塔顶俯瞰全城。
.  **蒙马特高地**：参观圣心大教堂，在爱墙前留念，感受艺术家气息。
*   **美食推荐**：法式蜗牛、马卡龙 (Ladurée)、油封鸭腿。

**🇬🇧 第二站：伦敦 (London) - 历史与现代 (4天)**
*   **交通衔接**：乘坐欧洲之星 (Eurostar) 高铁，2.5小时直达，体验海底隧道穿越。
*   **必去景点**：
.  **大英博物馆**：免费开放，藏品丰富，建议预留半天时间。
.  **伦敦眼 & 泰晤士河**：傍晚乘坐摩天轮，看日落下的议会大厦和大本钟。
.  **哈利波特片场**：哈迷必朝圣之地，需提前一个月以上购票。
*   **实用贴士**：
    *   **支付**：伦敦大部分公交支持 Contactless 银行卡直接刷卡，无需买票。
    *   **小费**：餐厅通常包含服务费，若未包含可给10%-15%。
    *   **电压**：英标插头 (品字形)，需自备转换器。
            """
        },
        {
            "id": "G004",
            "title": "三亚躺平指南：不赶路只度假",
            "type": "达人游记",
            "hot": "🌟",
            "description": "拒绝特种兵式打卡，这份攻略教你如何在三亚享受真正的海边慢生活。",
            "content": """
### 🏖️ 三亚 5天4晚 纯度假模式

**🏨 选湾策略 (非常重要!)**
*   **三亚湾**：离机场近，看日落最美，但水质一般，适合过渡一晚。
*   **大东海**：市区中心，吃喝玩乐最方便，性价比高，但人多嘈杂。
*   **亚龙湾**：沙质最好，海浪适中，五星级酒店云集，适合亲子和游泳。
*   **海棠湾**：奢华酒店聚集地，离免税店近，但风浪大**禁止下海**，适合泡酒店。

**🗓️ 悠闲行程建议**
*   **Day 1**: 抵达 -> 入住亚龙湾 -> 沙滩漫步 -> 海鲜大餐 (阿浪或林姐香味)。
*   **Day 2**: 睡到自然醒 -> 酒店泳池玩水 -> 下午前往**鹿回头公园**看全景夜景。
*   **Day 3**: **蜈支洲岛**一日游 (海水最清，项目最全) 或 就在酒店躺平做SPA。
*   **Day 4**: **cdf国际免税城**购物 (记得提前6小时购买提货) -> 椰子鸡火锅。
*   **Day 5**: 最后享用一次早餐 -> 购买热带水果特产 -> 返程。

**⚠️ 避坑与贴士**
*   **防晒**：紫外线极强，物理防晒 (帽子/防晒衣) 比防晒霜更管用。
*   **吃海鲜**：尽量去明码标价的大型市场或连锁店，路边拉客的大排档慎入。
*   **打车**：网约车比出租车更透明，尤其在景区附近。
            """
        },
        {
            "id": "G005",
            "title": "青甘大环线：穿越无人区的震撼",
            "type": "避坑指南",
            "hot": "⚠️",
            "description": "7天环游大西北，集湖泊、沙漠、戈壁、丹霞于一体，但这几点不注意会后悔。",
            "content": """
### 🐫 青甘大环线 7日硬核路书

**🗺️ 经典逆时针路线**
*   **D1**: 西宁 -> 日月山 -> 青海湖 (住黑马河)
*   **D2**: 茶卡盐湖 (天空之镜) -> 穿越柴达木盆地 -> 大柴旦
*   **D3**: 大柴旦翡翠湖 -> 南八仙雅丹 -> 敦煌 (鸣沙山月牙泉)
*   **D4**: 莫高窟 (需提前预约) -> 嘉峪关 -> 张掖七彩丹霞
*   **D5**: 张掖 -> 祁连大草原 -> 门源油菜花 (7月限定) -> 西宁

**🔴 核心避坑指南**
.  **莫高窟门票**：
    *   旺季 (7-8月) 必须提前30天在官网抢票！现场基本买不到A类票。
    *   如果没抢到，只能买应急票，看的洞窟少且不能看电影。
.  **穿衣误区**：
    *   不要只带裙子！西北早晚温差极大，即使是夏天，也要带冲锋衣或薄羽绒。
    *   颜色搭配：红色、白色衣服在盐湖和沙漠拍照最出片。
.  **饮食与高反**：
    *   沿途多为清真餐厅，请尊重当地习俗，勿携带猪肉制品。
    *   部分路段海拔3000m+，动作要慢，备好葡萄糖，第一晚尽量别洗澡。

**📸 绝美机位**
*   **U型公路**：G315国道上的网红路，**严禁站在路中间拍照**，非常危险！请在路基下拍摄。
*   **黑独山**：像月球表面一样的黑色山脉，目前尚未完全开发，越野车才能深入。
            """
        }
    ]

    if "preview_id" not in st.session_state:
        st.session_state.preview_id = None

    # 定义一个回调函数来处理点击事件
    def toggle_preview(guide_id):
        if st.session_state.preview_id == guide_id:
            st.session_state.preview_id = None
        else:
            st.session_state.preview_id = guide_id

    for guide in guides:
        with st.container():
            # 布局：大标题占大部分，预览按钮在右侧
            c1, c2 = st.columns([5, 1])

            with c1:
                st.subheader(f"{guide['title']} {guide['hot']}")
                st.caption(f"类型: {guide['type']} | ID: {guide['id']}")
                st.markdown(f"*{guide['description']}*")

            with c2:
                # 垂直居中稍微有点难，直接放按钮
                st.write("")

                # 1. 判断当前状态，决定按钮文字
                is_expanded = (st.session_state.preview_id == guide['id'])
                button_label = "收起" if is_expanded else "阅读全文"

                # 2. 使用 on_click 回调函数更新状态
                # args 传递参数给回调函数
                st.button(
                    button_label,
                    key=f"btn_{guide['id']}",
                    on_click=toggle_preview,
                    args=(guide['id'],)
                )

            # 预览内容区域
            if st.session_state.preview_id == guide['id']:
                with st.container():
                    st.info(f"📖 正在阅读：{guide['title']}")
                    st.markdown(guide['content'])
                    st.divider()  # 预览结束加个分割线
            else:
                st.divider()  # 普通状态下的分割线


# --- 5. 个人中心 (原系统设置) ---
def user_center():
    st.header("👤 个人中心")

    tab1, tab2 = st.tabs(["我的偏好", "上传游记"])

    with tab1:
        st.subheader("旅行偏好设置")
        with st.form("pref_form"):
            st.multiselect("感兴趣的目的地", ["欧洲", "美洲", "东南亚", "国内西北"], default=["欧洲"])
            st.checkbox("接收低价机票推送", value=True)
            st.radio("住宿首选", ["酒店", "民宿", "青旅"], index=0)
            st.form_submit_button("保存更改")


    with tab2:
        st.subheader("分享您的旅程")
        # 权限判断：仅 VIP 会员可用
        if st.session_state.user_ctx.get('level') == "VIP会员":
            st.info("上传游记文档分享您的精彩旅程，文件会进入知识库，可在 AI 旅行顾问中继续追问。")

            uploaded_file = st.file_uploader("选择文件", type=["pdf", "docx", "txt"])
            if uploaded_file:
                title = st.text_input("给游记起个标题")
                category = st.selectbox("攻略分类", ["达人游记", "官方指南", "避坑指南", "美食推荐", "路线规划"])
                access_level = st.selectbox("可见范围", ["公开", "VIP会员"])
                if st.button("上传并发布"):
                    if not title.strip():
                        st.warning("请先填写标题")
                        return
                    with st.spinner("上传中..."):
                        try:
                            response = upload_user_guide(uploaded_file, title.strip(), category, access_level)
                            if response.status_code == 200:
                                result = response.json()
                                st.success(f"上传成功！已写入 {result.get('chunks', 0)} 个知识片段。")
                                if not result.get("metadata_saved", True):
                                    st.warning(f"文档已进入知识库，但上传记录保存失败：{result.get('metadata_error')}")
                                else:
                                    st.info("可以直接在 AI 旅行顾问里继续追问文档中的路线、避坑和预算细节。")
                            else:
                                st.error(f"上传失败：{get_error_detail(response)}")
                        except Exception as e:
                            st.error(f"上传失败：{str(e)}")
        else:
            st.warning("🔒 抱歉，上传游记功能专属特权，仅限【VIP会员】使用。请升级您的APP等级。")


# --- 主页面逻辑 ---
def main_page():
    # 顶部导航
    with st.container():
        # 1. 定义图标和选项列表
        options = ["AI旅行顾问", "景点查询", "行程规划", "攻略游记", "个人中心"]
        icons = ["chat-dots", "geo-alt", "calendar-check", "book", "person-circle"]

        # 2. 确保 session_state 中有 selected_tab，如果没有则初始化为第一个选项
        if 'selected_tab' not in st.session_state:
            st.session_state.selected_tab = options[0]

        # 3. 计算当前应该高亮的 index
        try:
            default_index = options.index(st.session_state.selected_tab)
        except ValueError:
            default_index = 0

        # 4. 渲染菜单，关键点在于 manual_select 参数的使用 (如果支持)
        # 或者更通用的做法：不依赖 on_change，而是直接接收返回值并立即更新

        selected = option_menu(
            menu_title=None,
            options=options,
            icons=icons,
            default_index=default_index,  # 这里很重要，必须动态绑定
            orientation="horizontal",
            key="top_nav_menu"  # 给组件一个唯一的 key，但不要和 session_state.selected_tab 同名，避免冲突
        )

        # 5. 关键修复逻辑：检测点击变化并刷新
        # 如果组件返回的值(selected)与当前状态不一致，说明用户点击了新标签
        if selected != st.session_state.selected_tab:
            st.session_state.selected_tab = selected
            st.rerun()  # 强制立即重新运行脚本，确保 UI 高亮立马更新！

    # 侧边栏：用户信息卡片
    user_ctx = st.session_state.get('user_ctx', {})
    st.sidebar.markdown(
        build_sidebar_profile_card(
            user_ctx.get('user_id', 'User'),
            user_ctx.get('level', '普通游客'),
            user_ctx.get('preference', '旅行偏好'),
        ),
        unsafe_allow_html=True,
    )

    st.sidebar.divider()
    if st.sidebar.button("🧹 清空对话记录"):
        st.session_state.chat_history = []
        st.rerun()

    if st.sidebar.button("🚪 退出登录"):
        st.session_state.user_ctx = None
        st.rerun()

    # 页面路由 - 使用 session_state.selected_tab 来判断显示哪个页面
    if st.session_state.selected_tab == "AI旅行顾问":
        travel_advisor()
    elif st.session_state.selected_tab == "景点查询":
        spot_search()
    elif st.session_state.selected_tab == "行程规划":
        trip_planner()
    elif st.session_state.selected_tab == "攻略游记":
        travel_guides()
    elif st.session_state.selected_tab == "个人中心":
        user_center()


# --- 应用入口 ---
if 'user_ctx' in st.session_state and st.session_state.user_ctx:
    main_page()
else:
    login_page()
