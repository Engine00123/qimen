import streamlit as st
import datetime
import requests
from lunar_python import Lunar, Solar

# ==========================================
# 1. 核心算法 (稳定版)
# ==========================================
class QiMenEngine:
    def __init__(self, dt):
        self.dt = dt
        self.solar = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0)
        self.lunar = self.solar.getLunar()
        self.GANS = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸']
        self.ZHI = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥']
        self.BASE = {
            1: {'s':'天蓬', 'm':'休'}, 8: {'s':'天任', 'm':'生'},
            3: {'s':'天冲', 'm':'伤'}, 4: {'s':'天辅', 'm':'杜'},
            9: {'s':'天英', 'm':'景'}, 2: {'s':'天芮', 'm':'死'},
            7: {'s':'天柱', 'm':'惊'}, 6: {'s':'天心', 'm':'开'},
            5: {'s':'天禽', 'm':''}
        }

    def run_calculation(self):
        gz_year = self.lunar.getYearInGanZhi()
        gz_month = self.lunar.getMonthInGanZhi()
        gz_day = self.lunar.getDayInGanZhi()
        gz_time = self.lunar.getTimeInGanZhi()
        jieqi = self.lunar.getPrevJieQi(True).getName()
        is_yang = jieqi in ['冬至','小寒','大寒','立春','雨水','惊蛰','春分','清明','谷雨','立夏','小满','芒种']
        z_map = {'子':0, '午':0, '卯':0, '酉':0, '寅':1, '申':1, '巳':1, '亥':1, '辰':2, '戌':2, '丑':2, '未':2}
        yuan = z_map.get(gz_day[1], 0)
        ju_map = {
            '冬至': [1,7,4], '小寒': [2,8,5], '大寒': [3,9,6], '立春': [8,5,2], 
            '雨水': [9,6,3], '惊蛰': [1,7,4], '春分': [3,9,6], '清明': [4,1,7], 
            '谷雨': [5,2,8], '立夏': [4,1,7], '小满': [5,2,8], '芒种': [6,3,9],
            '夏至': [9,3,6], '小暑': [8,2,5], '大暑': [7,1,4], '立秋': [2,5,8], 
            '处暑': [1,4,7], '白露': [9,3,6], '秋分': [7,1,4], '寒露': [6,9,3], 
            '霜降': [5,8,2], '立冬': [6,9,3], '小雪': [5,8,2], '大雪': [4,7,1]
        }
        ju = ju_map.get(jieqi, [1,1,1])[yuan]
        liuyi = ['戊', '己', '庚', '辛', '壬', '癸', '丁', '丙', '乙']
        path = [1,8,3,4,9,2,7,6,5] if is_yang else [9,2,7,6,1,8,3,4,5]
        di_pan = {path[(path.index(ju) + i) % 9]: gan for i, gan in enumerate(liuyi)}
        h_idx = self.GANS.index(gz_time[0])
        z_idx = self.ZHI.index(gz_time[1])
        diff = (h_idx - z_idx) % 12
        xun_shou = {0:'戊', 10:'己', 8:'庚', 6:'辛', 4:'壬', 2:'癸'}.get(diff, '戊')
        try: xun_gong = next(k for k,v in di_pan.items() if v == xun_shou)
        except: xun_gong = ju
        real_xg = xun_gong
        orig_s = self.BASE[xun_gong]['s']
        orig_m = self.BASE[xun_gong]['m']
        if xun_gong == 5: orig_s, orig_m, real_xg = '天禽', '死', 2
        t_gan = xun_shou if gz_time[0] == '甲' else gz_time[0]
        tgt_g = next((k for k,v in di_pan.items() if v == t_gan), real_xg)
        stars = ['天蓬','天任','天冲','天辅','天英','天芮','天柱','天心']
        gongs = [1, 8, 3, 4, 9, 2, 7, 6]
        s_base = orig_s if orig_s != '天禽' else '天芮'
        off_s = gongs.index(tgt_g) - stars.index(s_base)
        tian_pan = {gongs[(i + off_s)%8]: s for i, s in enumerate(stars)}
        steps = (z_idx - ((self.GANS.index(xun_shou)-diff)%12)) % 12
        try: m_start = gongs.index(real_xg)
        except: m_start = gongs.index(2)
        m_end = (m_start + steps) % 8 if is_yang else (m_start - steps) % 8
        m_tgt = gongs[m_end]
        mens = ['休','生','伤','杜','景','死','惊','开']
        off_m = gongs.index(m_tgt) - mens.index(orig_m)
        ren_pan = {gongs[(i + off_m)%8]: m for i, m in enumerate(mens)}
        shen_seq = ['值符','腾蛇','太阴','六合','白虎','玄武','九地','九天']
        if not is_yang: shen_seq = ['值符','九天','九地','玄武','白虎','六合','太阴','腾蛇']
        zf_idx = gongs.index(tgt_g)
        shen_pan = {gongs[(zf_idx+i)%8]: s for i, s in enumerate(shen_seq)}
        tian_gan = {}
        for g, s in tian_pan.items():
            base = next(k for k,v in self.BASE.items() if v['s'] in s)
            tian_gan[g] = di_pan.get(base, '')
        grid = {}
        for g in [1,8,3,4,9,2,7,6,5]:
            c = {'shen': shen_pan.get(g, ''), 'star': tian_pan.get(g, ''), 'men': ren_pan.get(g, ''), 'gan_t': tian_gan.get(g, ''), 'gan_d': di_pan.get(g, '')}
            if '天芮' in c['star']: 
                c['gan_t'] += di_pan.get(5,'')
                c['star'] = '天芮'
            grid[g] = c
        return {"ganzhi": f"{gz_year} {gz_month} {gz_day} {gz_time}", "jieqi": f"{jieqi} · {'阳' if is_yang else '阴'}遁{ju}局", "xun": f"旬首 {xun_shou} · 值符 {orig_s} · 值使 {orig_m}", "grid": grid}

# ==========================================
# 2. 界面与样式 (UI Unified)
# ==========================================

st.set_page_config(page_title="奇门遁甲", layout="centered", page_icon="☯️")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@300;500;700&display=swap');
    
    .stApp { background-color: #050505; color: #dcdcdc; font-family: 'Noto Serif SC', serif; }
    header, footer { display: none !important; }
    
    /* 输入框优化 */
    [data-testid="stForm"] { border: none !important; padding: 0 !important; }
    div[data-testid="InputInstructions"] { display: none !important; }
    div[data-testid="stTextInput"] svg, button[aria-label="Show password"] { display: none !important; }
    
    .stTextInput > div > div {
        background-color: #0c0c0c !important; 
        border: 1px solid #222 !important; 
        border-radius: 0px !important;     
    }
    .stTextInput input {
        text-align: center; color: #ccc; font-size: 0.9rem; letter-spacing: 2px;
        font-family: 'Noto Serif SC', serif; padding: 8px;
    }

    /* 按钮优化 */
    .stButton, .stFormSubmitButton { display: flex; justify-content: center; width: 100%; border: none !important; }
    .stButton button, .stFormSubmitButton button {
        background: transparent !important; border: 1px solid #333 !important; color: #888 !important;
        padding: 8px 30px !important; width: auto !important; min-width: 120px;
        font-family: 'Noto Serif SC', serif !important; font-size: 0.9rem !important; letter-spacing: 4px !important;
        border-radius: 2px !important; transition: all 0.3s ease !important; margin-top: 20px !important;
        white-space: nowrap !important;
    }
    .stButton button:hover, .stFormSubmitButton button:hover {
        border-color: #bbb !important; color: #fff !important; background: rgba(255,255,255,0.05) !important;
    }

    /* 标题 */
    .main-title {
        font-size: 3rem; text-align: center; letter-spacing: 0.8rem; color: #eee;
        margin-top: 20vh; margin-bottom: 40px; text-shadow: 0 0 15px rgba(255,255,255,0.1); font-weight: 300;
    }
    .result-title {
        font-size: 2.2rem; text-align: center; letter-spacing: 0.5rem; color: #eee;
        margin-top: 5vh; margin-bottom: 30px; font-weight: 300;
    }

    /* 九宫格 */
    .grid-wrapper {
        display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px;
        max-width: 420px; margin: 0 auto;
        border: 1px solid #1a1a1a; background: #000; padding: 4px;
    }
    .gong-cell { aspect-ratio: 1; background: #080808; border: 1px solid #141414; position: relative; }
    .p-shen { position: absolute; top: 4px; width: 100%; text-align: center; font-size: 0.7rem; color: #666; }
    .p-star { position: absolute; bottom: 6px; left: 6px; font-size: 0.75rem; color: #888; }
    .p-men  { position: absolute; bottom: 6px; right: 6px; font-size: 1.1rem; font-weight: bold; color: #ddd; }
    .p-gt   { position: absolute; top: 30%; left: 25%; font-size: 1.2rem; font-weight: bold; color: #fff; }
    .p-gd   { position: absolute; bottom: 30%; right: 25%; font-size: 0.9rem; color: #555; }
    .p-mid  { width: 100%; height: 100%; display: flex; flex-direction: column; justify-content: center; align-items: center; color: #444; font-size: 0.8rem; }
    
    .info-txt { text-align: center; color: #555; font-size: 0.8rem; margin: 15px 0 10px 0; font-family: 'Noto Serif SC', serif;}
    
    /* -------------------------------------------
       统一的分析结果样式
       ------------------------------------------- */
    .ai-container {
        margin-top: 40px; 
        border-top: 1px solid #1a1a1a; 
        padding-top: 20px; 
        max-width: 600px; 
        margin-left: auto; 
        margin-right: auto;
    }

    /* 统一的标题样式 (局势、象意、运筹 共享) */
    .ai-header { 
        color: #ccc; 
        text-align: center; 
        margin: 40px 0 20px 0; 
        font-size: 1.1rem; 
        letter-spacing: 3px; 
        font-weight: bold; 
    }

    /* 统一的段落样式 (所有内容 共享) */
    .ai-text { 
        color: #999; 
        font-size: 0.95rem; 
        line-height: 1.8; 
        text-align: justify; 
        margin-bottom: 20px;
    }

    /* 运筹决策的小标题样式 (内嵌于 ai-text 中) */
    .stg-label {
        color: #e0e0e0; /* 亮色强调 */
        font-weight: bold;
        display: block; /* 强制换行 */
        margin-top: 15px; /* 上间距 */
        margin-bottom: 5px; /* 下间距 */
    }

</style>
""", unsafe_allow_html=True)

# 状态管理
if 'api_key' not in st.session_state: st.session_state.api_key = ''
if 'result' not in st.session_state: st.session_state.result = None
if 'analysis' not in st.session_state: st.session_state.analysis = None

# ==========================================
# 3. 页面逻辑流
# ==========================================

if not st.session_state.api_key:
    st.markdown("<div class='main-title'>奇門遁甲</div>", unsafe_allow_html=True)
    with st.form("auth_form"):
        c1, c2, c3 = st.columns([1, 0.6, 1])
        with c2:
            k = st.text_input("k", type="password", placeholder=" ", label_visibility="collapsed")
            sub = st.form_submit_button("叩 问 天 机")
            if sub and k:
                st.session_state.api_key = k
                st.rerun()

else:
    if st.session_state.result is None:
         st.markdown("<div class='main-title'>奇門遁甲</div>", unsafe_allow_html=True)
    else:
         st.markdown("<div class='result-title'>奇門遁甲</div>", unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 0.6, 1])
    with c2:
        if st.button("起 局 推 演"):
            try:
                eng = QiMenEngine(datetime.datetime.now())
                st.session_state.result = eng.run_calculation()
                st.session_state.analysis = None
            except Exception as e:
                st.error(f"排盘错误: {e}")

    if st.session_state.result:
        d = st.session_state.result
        grid = d['grid']
        st.markdown(f"<div class='info-txt'>{d['ganzhi']}<br>{d['jieqi']} | {d['xun']}</div>", unsafe_allow_html=True)
        
        cells_html = ""
        order = [4, 9, 2, 3, 5, 7, 8, 1, 6]
        for i in order:
            c = grid[i]
            if i == 5:
                cells_html += f"<div class='gong-cell'><div class='p-mid'>中五<br>{c['gan_d']}</div></div>"
            else:
                s_name = c['star'].replace('天','')
                cells_html += f"<div class='gong-cell'><span class='p-shen'>{c['shen']}</span><span class='p-gt'>{c['gan_t']}</span><span class='p-gd'>{c['gan_d']}</span><span class='p-star'>{s_name}</span><span class='p-men'>{c['men']}</span></div>"
        
        st.markdown(f"<div class='grid-wrapper'>{cells_html}</div>", unsafe_allow_html=True)

        if not st.session_state.analysis:
            with st.spinner(""):
                try:
                    p_info = " ".join([f"{k}宫[{v['shen']},{v['star']},{v['men']},天{v['gan_t']}地{v['gan_d']}]" for k,v in grid.items() if k!=5])
                    prompt = f"""
                    你是一位精通奇门遁甲的战略顾问。基于盘面：{d['jieqi']} {d['xun']} \n{p_info}
                    请输出分析报告，格式严格如下（不要用列表，不要用代码块）：
                    
                    【局势总断】
                    (内容...)

                    【象意解构】
                    (内容...)

                    【运筹决策】
                    [功名]: (建议内容...)
                    [利禄]: (建议内容...)
                    [情缘]: (建议内容...)
                    [身心]: (建议内容...)
                    
                    要求：
                    1. 运筹决策中，每一项建议都写成一段完整的话，不要用 bullet points。
                    2. 语气冷静、客观、简练。
                    """
                    headers = {"Authorization": f"Bearer {st.session_state.api_key}", "Content-Type": "application/json"}
                    res = requests.post("https://api.deepseek.com/chat/completions", json={
                        "model": "deepseek-chat",
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 1.0
                    }, headers=headers)
                    if res.status_code == 200:
                        st.session_state.analysis = res.json()['choices'][0]['message']['content']
                except: pass

        if st.session_state.analysis:
            txt = st.session_state.analysis
            
            # 1. 统一标题样式 (使用 .ai-header)
            txt = txt.replace("【局势总断】", "<div class='ai-header'>❖ 局 势 总 断 ❖</div>")
            txt = txt.replace("【象意解构】", "<div class='ai-header'>❖ 象 意 解 构 ❖</div>")
            txt = txt.replace("【运筹决策】", "<div class='ai-header'>❖ 运 筹 决 策 ❖</div>")
            
            # 2. 处理“运筹决策”的小标题
            # 逻辑：将 "[功名]:" 替换为 "<span class='stg-label'>· 功名</span>"
            # 这样它们就会在 .ai-text 容器内显示，享受完全一致的字体、行高和对齐方式。
            for key in ["功名", "利禄", "情缘", "身心"]:
                txt = txt.replace(f"[{key}]：", f"[{key}]:") # 兼容中文冒号
                txt = txt.replace(f"[{key}]:", f"<span class='stg-label'>· {key}</span>")
            
            # 3. 包裹在统一容器中 (使用 .ai-text)
            # 此时，所有的文字（包括局势总断的正文、运筹决策的正文）都在 .ai-text 下
            # 只有标题被 .ai-header 隔开
            
            # 为了让 HTML 结构正确，我们先把标题作为分割点
            # 实际上，直接把整段文字放进 ai-text 里，然后标题用 block div 撑开即可
            # 浏览器渲染引擎会自动处理 div (header) 在 div (text) 内部的情况，或者我们可以分段渲染
            
            # 简单粗暴但有效的渲染方式：
            st.markdown(f"<div class='ai-container'><div class='ai-text'>{txt}</div></div>", unsafe_allow_html=True)