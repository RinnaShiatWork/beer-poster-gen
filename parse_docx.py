"""
Word 文档解析器
===============
解析编辑人员给的日程表 .docx 文件，提取中英文数据，
返回可以直接传给 generate_both() 的数据结构。

文档结构规律：
  - 中文部分在前，英文部分在后，用大段空行分隔
  - 每个部分：标题行 → 日期行 → 空行 → #01 活动 → #02 活动 → … → #出行贴士
  - 活动块之间用空行分隔
  - 活动块第一行以 #01 / #02 / #03 等开头
  - 出行贴士以 #出行贴士 / #Travel Tips 开头
"""

import re
from docx import Document


def parse_schedule_docx(source):
    """
    解析日程表 Word 文档。

    参数：
      source: 文件路径 (str) 或 BytesIO 对象（Streamlit 上传）

    返回：
      (data_cn, data_en, city_name)
      可以直接传给 generate_both(data_cn, data_en, city_name)
    """
    doc = Document(source)

    # 收集所有非空段落
    lines = []
    for p in doc.paragraphs:
        text = p.text.strip()
        # 去掉零宽字符
        text = text.replace("\u200b", "").replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "")
        lines.append(text)

    # 按大段空行（连续 3+ 空行）分成中文和英文两部分
    cn_lines, en_lines = _split_cn_en(lines)

    # 解析中文部分
    data_cn = _parse_section(cn_lines, lang="cn")
    # 解析英文部分
    data_en = _parse_section(en_lines, lang="en")

    # 从中文标题提取城市名（如 "大师杯重庆站日程表" → "重庆站"）
    city_name = _extract_city(data_cn.get("_raw_title", ""))

    # 英文版 city 用中文城市名（因为输出文件名用中文）
    data_en["city"] = city_name

    # 英文版的额外配置
    data_en["title_font_size"] = 80
    data_en["title_line_spacing"] = 1.0

    return data_cn, data_en, city_name


def _split_cn_en(lines):
    """按连续空行把段落分成中文和英文两块。"""
    # 找到最长的连续空行段
    max_gap_start = -1
    max_gap_len = 0
    i = 0
    while i < len(lines):
        if lines[i] == "":
            gap_start = i
            while i < len(lines) and lines[i] == "":
                i += 1
            gap_len = i - gap_start
            if gap_len > max_gap_len:
                max_gap_len = gap_len
                max_gap_start = gap_start
        else:
            i += 1

    if max_gap_len >= 3 and max_gap_start > 0:
        cn_lines = lines[:max_gap_start]
        en_lines = lines[max_gap_start + max_gap_len:]
    else:
        # 没有明显分隔，全部当中文
        cn_lines = lines
        en_lines = []

    return cn_lines, en_lines


def _parse_section(lines, lang="cn"):
    """
    解析一个语言段落，返回 data 字典。
    """
    if not lines:
        return {}

    # 过滤掉空行，但保留结构
    data = {}

    # 第 1 行：标题（如 "大师杯重庆站日程表"）
    data["_raw_title"] = lines[0] if lines else ""

    # 第 2 行：日期（如 "5月16日-5月18日"）
    data["dates"] = lines[1] if len(lines) > 1 else ""

    # 从第 3 行开始，按 #数字 和 #贴士 分块
    events = []
    tips_title = ""
    tips_body = ""

    current_event = None
    in_tips = False

    for line in lines[2:]:
        if line == "":
            # 空行 = 分块
            if current_event and not in_tips:
                events.append(current_event)
                current_event = None
            continue

        # 检测出行贴士
        if line.startswith("#出行贴士") or line.startswith("#Travel Tips"):
            if current_event:
                events.append(current_event)
                current_event = None
            in_tips = True
            tips_title = line
            continue

        if in_tips:
            tips_body = (tips_body + "\n" + line).strip() if tips_body else line
            continue

        # 检测活动标题（#01、#02、#03…）
        if re.match(r"^#\d{2}\s", line):
            if current_event:
                events.append(current_event)
            current_event = {"title": line, "detail": ""}
            continue

        # 其他行 = 当前活动的详情
        if current_event:
            if current_event["detail"]:
                current_event["detail"] += "\n" + line
            else:
                current_event["detail"] = line

    # 别忘了最后一块
    if current_event and not in_tips:
        events.append(current_event)

    # 组装 data
    city = _extract_city(data["_raw_title"]) if lang == "cn" else data["_raw_title"]
    data["city"] = city if lang == "cn" else _extract_city(lines[0]) if lines else ""
    data["events"] = events

    if tips_title:
        data["tips_title"] = tips_title
    if tips_body:
        data["tips_body"] = tips_body

    # 中文标题默认格式
    if lang == "cn":
        data["city"] = _extract_city(data["_raw_title"])
        # title 和 subtitle 让 generate_schedule 用默认值
    else:
        # 英文标题直接用原文
        data["title"] = data["_raw_title"]
        data["subtitle"] = data["dates"]
        data["city"] = _extract_city(data["_raw_title"])

    return data


def _extract_city(title):
    """
    从标题提取城市站名。
    "大师杯重庆站日程表" → "重庆站"
    "Schedule for Master Cup Chongqing Station" → "重庆站"（这里用不到，英文版 city 跟中文版一样）
    """
    # 中文：找 "大师杯XX站" → 取 "XX站"（城市名通常 2-3 个字）
    m = re.search(r"大师杯([\u4e00-\u9fff]{2,4}站)", title)
    if m:
        return m.group(1)
    # 兜底：找任意 "X站"
    m = re.search(r"([\u4e00-\u9fff]{2,4}站)", title)
    if m:
        return m.group(1)
    # 兜底：返回原标题
    return title


# ── 测试 ──
if __name__ == "__main__":
    import json

    print("=== 测试：重庆站 ===\n")
    cn, en, city = parse_schedule_docx("assets/大师杯重庆站日程表.docx")
    print(f"城市: {city}")
    print(f"CN events: {len(cn['events'])}")
    print(f"EN events: {len(en['events'])}")
    print(f"\nCN data:")
    print(json.dumps(cn, ensure_ascii=False, indent=2))
    print(f"\nEN data:")
    print(json.dumps(en, ensure_ascii=False, indent=2))

    print("\n\n=== 测试：天津站 ===\n")
    cn, en, city = parse_schedule_docx("assets/大师杯天津站日程表.docx")
    print(f"城市: {city}")
    print(f"CN events: {len(cn['events'])}")
    print(f"EN events: {len(en['events'])}")
