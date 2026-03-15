"""
Beer Poster Generator — Streamlit UI
=====================================
可视化界面：选项目 → 填内容 → 点生成 → 看预览

启动方式：
  streamlit run app.py
"""

import streamlit as st
from PIL import Image
import os
import io

# ── 页面配置 ──
st.set_page_config(
    page_title="Beer Poster Generator",
    page_icon="🍺",
    layout="wide",
)

# ── 预览区灰色背景 ──
st.markdown("""
<style>
[data-testid="stImage"] {
    background-color: #f0f0f0;
    border-radius: 8px;
    padding: 8px;
}
</style>
""", unsafe_allow_html=True)

# ── 侧边栏：项目切换 ──
st.sidebar.image("assets/logoMain.png", use_container_width=True)
st.sidebar.title("线上物料生成器")
project = st.sidebar.radio(
    "选择项目",
    ["1. 公众号封面", "2. 比赛宣传图", "3. 比赛详情长图"],
    index=0,
)

st.sidebar.markdown("---")
st.sidebar.caption("Talos 大师杯 线上物料生成器 · by RinnaShi 2026")


# ── 初始化 session_state ──
if "result_image" not in st.session_state:
    st.session_state.result_image = None
if "result_paths" not in st.session_state:
    st.session_state.result_paths = []
if "preview_bytes" not in st.session_state:
    st.session_state.preview_bytes = None

# 切换项目时清空预览
if "current_project" not in st.session_state:
    st.session_state.current_project = project
elif st.session_state.current_project != project:
    st.session_state.current_project = project
    st.session_state.result_image = None
    st.session_state.result_paths = []
    st.session_state.preview_bytes = None


# ══════════════════════════════════════════
#  项目 1：公众号封面
# ══════════════════════════════════════════
if project == "1. 公众号封面":
    col_preview, col_form = st.columns([3, 2])

    with col_form:
        st.subheader("公众号封面")
        cn = st.text_input("中文文字 *", placeholder="杭州站")
        en = st.text_input("英文文字（选填）", placeholder="HANGZHOU")
        date = st.text_input("日期文字（选填）", placeholder="4.9 - 4.12")

        generate_btn = st.button("生成封面", type="primary", use_container_width=True)

        if generate_btn:
            if not cn:
                st.error("请填写中文文字")
            else:
                from templates.cover.generate_cover import generate_cover
                import tempfile

                data = {"cn": cn}
                if en:
                    data["en"] = en
                if date:
                    data["date"] = date

                with st.spinner("生成中..."):
                    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                    tmp.close()
                    generate_cover(data, output_path=tmp.name)

                    with open(tmp.name, "rb") as f:
                        st.session_state.preview_bytes = f.read()
                    os.unlink(tmp.name)

                    st.session_state.cover_default_name = f"封面_{cn}.png"

                st.rerun()

        # ── 保存按钮（始终显示，无预览时 disabled）──
        has_preview = st.session_state.preview_bytes is not None
        st.download_button(
            label="保存到本地",
            data=st.session_state.preview_bytes or b"",
            file_name=st.session_state.get("cover_default_name", "封面.png"),
            mime="image/png",
            use_container_width=True,
            disabled=not has_preview,
        )

    with col_preview:
        if st.session_state.preview_bytes:
            st.image(st.session_state.preview_bytes, caption="预览（未保存）", use_container_width=True)
        else:
            template = "assets/template_cover.png"
            if os.path.exists(template):
                st.image(template, caption="底图预览", use_container_width=True)
            else:
                st.info("底图预览（未找到 template_cover.png）")


# ══════════════════════════════════════════
#  项目 2：比赛宣传图
# ══════════════════════════════════════════
elif project == "2. 比赛宣传图":
    col_preview, col_form = st.columns([3, 2])

    with col_form:
        st.subheader("比赛宣传图")

        group = st.radio(
            "组别",
            ["home — 家庭酿酒组", "pro — 职业酿酒组", "both — 两组都生成"],
            horizontal=True,
        )
        group_key = group.split(" — ")[0]

        st.markdown("**城市信息**")
        city_cn = st.text_input("中文城市名", placeholder="杭州")
        city_en = st.text_input("英文城市名", placeholder="HangZhou")

        st.markdown("**比赛日期**")
        comp_date = st.text_input("比赛日期", placeholder="4.11 - 4.12")
        comp_weekday = st.text_input("比赛星期", placeholder="星期六 星期日")

        st.markdown("**报名截止**")
        reg_date = st.text_input("报名截止时间", placeholder="3.28  18:00")
        reg_weekday = st.text_input("报名截止星期", placeholder="星期五")

        st.markdown("**作品接收截止**")
        entry_date = st.text_input("作品接收截止", placeholder="4.4  18:00")
        entry_weekday = st.text_input("作品接收截止星期", placeholder="星期五")

        generate_btn = st.button("生成宣传图", type="primary", use_container_width=True)

        if generate_btn:
            from generate import generate_poster

            text_data = {
                "city_cn": city_cn or None,
                "city_en": city_en or None,
                "comp_date": comp_date or None,
                "comp_weekday": comp_weekday or None,
                "reg_date": reg_date or None,
                "reg_weekday": reg_weekday or None,
                "entry_date": entry_date or None,
                "entry_weekday": entry_weekday or None,
            }

            paths = []
            with st.spinner("生成中..."):
                if group_key == "both":
                    p1 = generate_poster("home", text_data)
                    p2 = generate_poster("pro", text_data)
                    if p1:
                        paths.append(p1)
                    if p2:
                        paths.append(p2)
                else:
                    p = generate_poster(group_key, text_data)
                    if p:
                        paths.append(p)

            if paths:
                st.session_state.result_image = paths[0]
                st.session_state.result_paths = paths
                st.success(f"已生成 {len(paths)} 张: {', '.join(paths)}")
                st.rerun()

    with col_preview:
        if st.session_state.result_paths:
            for p in st.session_state.result_paths:
                if os.path.exists(p):
                    label = "家庭酿酒组" if "home" in p else "职业酿酒组"
                    st.image(p, caption=label, use_container_width=True)
        else:
            # 根据组别选择显示对应底图
            if group_key == "home":
                t = "assets/template_Home.png"
                if os.path.exists(t):
                    st.image(t, caption="底图预览（家庭酿酒组）", use_container_width=True)
            elif group_key == "pro":
                t = "assets/template_Pro.png"
                if os.path.exists(t):
                    st.image(t, caption="底图预览（职业酿酒组）", use_container_width=True)
            else:  # both
                t1 = "assets/template_Home.png"
                t2 = "assets/template_Pro.png"
                if os.path.exists(t1):
                    st.image(t1, caption="底图预览（家庭酿酒组）", use_container_width=True)
                if os.path.exists(t2):
                    st.image(t2, caption="底图预览（职业酿酒组）", use_container_width=True)


# ══════════════════════════════════════════
#  项目 3：比赛详情长图
# ══════════════════════════════════════════
elif project == "3. 比赛详情长图":
    col_preview, col_form = st.columns([3, 2])

    with col_form:
        st.subheader("比赛详情长图（日程表）")

        uploaded = st.file_uploader(
            "上传日程表 Word 文档",
            type=["docx"],
            help="编辑人员给的 .docx 文件，包含中英文日程信息",
        )

        if uploaded:
            from parse_docx import parse_schedule_docx

            data_cn, data_en, city_name = parse_schedule_docx(io.BytesIO(uploaded.read()))

            st.markdown(f"**解析结果：**")
            st.markdown(f"- 城市：**{city_name}**")
            st.markdown(f"- 日期：{data_cn.get('dates', '—')}")
            st.markdown(f"- 中文活动数：**{len(data_cn.get('events', []))}** 个")
            st.markdown(f"- 英文活动数：**{len(data_en.get('events', []))}** 个")

            if data_cn.get("tips_body"):
                st.markdown(f"- 出行贴士：{data_cn['tips_body'][:50]}...")

            # 保存解析数据到 session
            st.session_state.schedule_cn = data_cn
            st.session_state.schedule_en = data_en
            st.session_state.schedule_city = city_name

        generate_btn = st.button(
            "生成日程表",
            type="primary",
            use_container_width=True,
            disabled="schedule_cn" not in st.session_state,
        )

        if generate_btn and "schedule_cn" in st.session_state:
            from templates.schedule.generate_schedule import generate_both

            data_cn = st.session_state.schedule_cn
            data_en = st.session_state.schedule_en
            city_name = st.session_state.schedule_city

            with st.spinner("生成中（日程表较大，稍等）..."):
                paths = generate_both(data_cn, data_en, city_name=city_name)

            if paths:
                cn_path, en_path = paths
                st.session_state.result_image = cn_path
                st.session_state.result_paths = [cn_path, en_path]
                st.success(f"已生成: {cn_path}, {en_path}")
                st.rerun()

    with col_preview:
        if st.session_state.result_paths:
            for p in st.session_state.result_paths:
                if os.path.exists(p):
                    label = "中文版" if "_CN" in p else "英文版"
                    st.image(p, caption=label, use_container_width=True)
        else:
            # 默认显示 header 预览
            header = "assets/schedule_header.png"
            if os.path.exists(header):
                st.image(header, caption="日程表头部预览", use_container_width=True)
            else:
                st.info("上传 Word 文档后生成日程表")
