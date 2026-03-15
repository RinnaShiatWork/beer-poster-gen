"""
Schedule Long Image Generator
==============================
生成「城市站日程表」长图。

图片结构（从上到下）：
  ┌─────────────────┐
  │   Header 图片    │  ← assets/schedule_header.png
  ├─────────────────┤
  │   标题区         │  ← 红色背景 + 白色标题 + 日期（左对齐）
  ├─────────────────┤
  │   活动 #01       │  ← 白色标题 + 黄色详情
  │   活动 #02       │
  │   ...            │  ← 数量不固定，高度自适应
  ├─────────────────┤
  │   出行贴士       │  ← 深红背景，标题右对齐，正文左对齐
  ├─────────────────┤
  │   Footer 图片    │  ← assets/schedule_footer.png
  └─────────────────┘

数据格式：
  data = {
      "city": "杭州站",
      "dates": "5.16-5.18",
      "events": [
          {
              "title": "#01 塔罗斯·大师杯 侍酒师培训",
              "detail": "时间：5月16日（星期五）10:30-16:00\\n地点：HOPSCRAFT立吞...",
          },
      ],
      "tips_title": "#出行贴士",
      "tips_body": "活动期间当地温度23°C-36°C，天气良好，时有小雨",
  }

用法：
  from templates.schedule.generate_schedule import generate_schedule, generate_both
  generate_schedule(data, output_path="output/杭州站_日程表_CN.png")
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont


# ──────────────────────────────────────────────
#  工具函数
# ──────────────────────────────────────────────

def load_config(config_path=None):
    """读取配置文件"""
    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "config.json"
        )
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_font(font_path, font_size):
    """加载字体，找不到就用默认"""
    try:
        return ImageFont.truetype(font_path, font_size)
    except OSError:
        print(f"  ⚠ 找不到字体: {font_path}，用系统默认")
        return ImageFont.load_default()


def wrap_text(text, font, max_width):
    """
    按像素宽度自动换行（支持中英文混排）。
    \\n 强制换行，超宽自动折行。
    英文优先在空格处断行，不会把单词从中间劈开。
    中文没有空格的段落自动逐字符折行。
    """
    lines = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue

        # 按空格拆成"词"，中文段落没空格时整段是一个词，会走逐字符兜底
        words = paragraph.split(" ")
        current = ""

        for word in words:
            test = (current + " " + word) if current else word
            bbox = font.getbbox(test)

            if (bbox[2] - bbox[0]) <= max_width:
                # 还放得下，继续拼
                current = test
            elif current:
                # 放不下了，先把当前行存起来
                lines.append(current)
                # 检查这个词本身是否放得下一行
                bbox = font.getbbox(word)
                if (bbox[2] - bbox[0]) <= max_width:
                    current = word
                else:
                    # 单个词太长（比如中文长句或超长URL），逐字符折行
                    current = ""
                    for char in word:
                        test = current + char
                        bbox = font.getbbox(test)
                        if (bbox[2] - bbox[0]) > max_width and current:
                            lines.append(current)
                            current = char
                        else:
                            current = test
            else:
                # 第一个词就超宽，逐字符折行
                for char in word:
                    test = current + char
                    bbox = font.getbbox(test)
                    if (bbox[2] - bbox[0]) > max_width and current:
                        lines.append(current)
                        current = char
                    else:
                        current = test

        if current:
            lines.append(current)
    return lines


def text_height(text, font, max_width, line_h):
    """计算文字换行后的总高度"""
    lines = wrap_text(text, font, max_width)
    return len(lines) * line_h if lines else 0


def draw_text_block(draw, text, x, y, font, color, max_width, line_h,
                    align="left", canvas_width=None):
    """
    画一段自动换行的文字，返回占用的总高度。
    align: "left" 左对齐 / "center" 居中 / "right" 右对齐
    right 对齐时，文字右边缘在 canvas_width - x 处（和左边距对称）
    """
    lines = wrap_text(text, font, max_width)

    for i, line in enumerate(lines):
        ly = y + i * line_h
        bbox = font.getbbox(line)
        w = bbox[2] - bbox[0]

        if align == "center" and canvas_width:
            lx = (canvas_width - w) // 2
        elif align == "right" and canvas_width:
            lx = canvas_width - x - w
        else:
            lx = x

        draw.text((lx, ly), line, fill=color, font=font)

    return len(lines) * line_h if lines else 0


def alpha_rect(image, x1, y1, x2, y2, color):
    """画支持透明度的矩形"""
    w, h = x2 - x1, y2 - y1
    if w <= 0 or h <= 0:
        return
    strip = Image.new("RGBA", (w, h), tuple(color))
    image.alpha_composite(strip, (x1, y1))


# ──────────────────────────────────────────────
#  主函数
# ──────────────────────────────────────────────

def generate_schedule(data, output_path=None, config_path=None):
    """
    生成日程表长图。

    data 字段：
      city       : str   城市名（用于文件名）
      dates      : str   日期范围
      title      : str   (可选) 标题，默认 "{city} 日程表"
      subtitle   : str   (可选) 副标题，默认 = dates
      events     : list  [{"title": "...", "detail": "...时间/地点..."}, ...]
      tips_title : str   (可选) 贴士标题，如 "#出行贴士"
      tips_body  : str   (可选) 贴士正文
    """
    # ── 1. 配置 & 缩放 ──
    cfg = load_config(config_path)
    scale = cfg.get("scale", 1)
    W = int(cfg["width"] * scale)

    def s(v):
        """把 1x 值乘以 scale"""
        return int(v * scale)

    # 字号（已乘 scale）
    fs = {k: s(v) for k, v in cfg["font_sizes"].items()}

    # 加载字体
    fonts = {}
    for key, path in cfg["fonts"].items():
        fonts[key] = load_font(path, fs[key])

    # 间距（已乘 scale）
    pad_x = s(cfg["padding_x"])
    max_w = W - pad_x * 2
    ratio = cfg["line_spacing_ratio"]

    # 数据可以覆盖标题字号（英文标题可能需要不同字号）
    if "title_font_size" in data:
        fs["title"] = s(data["title_font_size"])
        fonts["title"] = load_font(cfg["fonts"]["title"], fs["title"])

    # 行高（标题行距可以单独覆盖，比如英文标题用 1.0 倍）
    title_ratio = data.get("title_line_spacing", ratio)
    title_lh = int(fs["title"] * title_ratio)
    subtitle_lh = int(fs["subtitle"] * ratio)
    evt_title_lh = int(fs["event_title"] * ratio)
    evt_detail_lh = int(fs["event_detail"] * ratio)
    tips_title_lh = int(fs["tips_title"] * ratio)
    tips_body_lh = int(fs["tips_body"] * ratio)

    # 颜色
    c = {k: tuple(v) for k, v in cfg["colors"].items()}

    # 区域间距（已乘 scale）
    ta = cfg["title_area"]
    ea = cfg["event_area"]
    tpa = cfg["tips_area"]

    # ── 2. Header / Footer ──
    header = Image.open(cfg["header_image"]).convert("RGBA")
    footer = Image.open(cfg["footer_image"]).convert("RGBA")

    if header.width != W:
        r = W / header.width
        header = header.resize((W, int(header.height * r)), Image.LANCZOS)
    if footer.width != W:
        r = W / footer.width
        footer = footer.resize((W, int(footer.height * r)), Image.LANCZOS)

    # ── 3. 高度预算 ──
    # 先确定标题文字（后面画的时候也用这两个变量）
    title_text = data.get("title", f"{data['city']} 日程表")
    subtitle_text = data.get("subtitle", data["dates"])

    # 标题区（auto-layout：标题紧凑高度 + gap + 副标题一行）
    # 用紧凑高度：去掉最后一行多余的行间距，这样 gap 是从文字底部开始算
    title_text_h = text_height(title_text, fonts["title"], max_w, title_lh)
    title_tight_h = title_text_h - (title_lh - fs["title"])
    title_area_h = (s(ta["padding_top"]) + title_tight_h
                    + s(ta["gap"]) + subtitle_lh + s(ta["padding_bottom"]))

    # 活动区
    evt_heights = []
    for event in data["events"]:
        t_h = text_height(event["title"], fonts["event_title"], max_w, evt_title_lh)
        d_h = text_height(event.get("detail", ""), fonts["event_detail"], max_w, evt_detail_lh)
        eh = s(ea["padding_top"]) + t_h
        if d_h > 0:
            eh += s(ea["title_detail_gap"]) + d_h
        eh += s(ea["padding_bottom"])
        evt_heights.append(eh)

    div_h = s(ea.get("divider_height", 0))
    events_area_h = sum(evt_heights) + max(0, len(evt_heights) - 1) * div_h

    # 贴士区
    tips_title_text = data.get("tips_title", "")
    tips_body_text = data.get("tips_body", "")
    tips_area_h = 0
    if tips_title_text or tips_body_text:
        tips_area_h = s(tpa["padding_top"])
        if tips_title_text:
            tips_area_h += text_height(tips_title_text, fonts["tips_title"], max_w, tips_title_lh)
            if tips_body_text:
                tips_area_h += s(tpa["title_body_gap"])
        if tips_body_text:
            tips_area_h += text_height(tips_body_text, fonts["tips_body"], max_w, tips_body_lh)
        tips_area_h += s(tpa["padding_bottom"])

    total_h = header.height + title_area_h + events_area_h + tips_area_h + footer.height

    print(f"  📐 尺寸: {W} x {total_h}")
    print(f"     Header {header.height}  |  标题 {title_area_h}  |  "
          f"活动 {events_area_h} ({len(data['events'])}条)  |  "
          f"贴士 {tips_area_h}  |  Footer {footer.height}")

    # ── 4. 创建画布 ──
    img = Image.new("RGBA", (W, total_h), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = 0

    # ── 5. Header ──
    img.paste(header, (0, 0))
    y += header.height

    # ── 6. 标题区（红色背景 + 白色大字左对齐）──
    draw.rectangle([(0, y), (W, y + title_area_h)], fill=c["bg_red"])

    title_align = ta.get("align", "left")

    ty = y + s(ta["padding_top"])
    actual_title_h = draw_text_block(draw, title_text, pad_x, ty,
                                     fonts["title"], c["text_white"], max_w, title_lh,
                                     align=title_align, canvas_width=W)

    # 紧凑高度：去掉最后一行多余的行间距
    actual_tight_h = actual_title_h - (title_lh - fs["title"])
    sy = ty + actual_tight_h + s(ta["gap"])
    draw_text_block(draw, subtitle_text, pad_x, sy,
                    fonts["subtitle"], c["text_white"], max_w, subtitle_lh,
                    align=title_align, canvas_width=W)

    y += title_area_h

    # ── 7. 活动条目区 ──
    for i, event in enumerate(data["events"]):
        eh = evt_heights[i]
        draw.rectangle([(0, y), (W, y + eh)], fill=c["bg_red"])

        ey = y + s(ea["padding_top"])

        # 标题（白色 Black）
        h = draw_text_block(draw, event["title"], pad_x, ey,
                            fonts["event_title"], c["text_white"],
                            max_w, evt_title_lh)
        ey += h

        # 详情（黄色 Bold）
        detail = event.get("detail", "")
        if detail:
            ey += s(ea["title_detail_gap"])
            draw_text_block(draw, detail, pad_x, ey,
                            fonts["event_detail"], c["text_yellow"],
                            max_w, evt_detail_lh)

        y += eh

        # 分割线（如果 divider_height > 0 才画）
        if div_h > 0 and i < len(data["events"]) - 1:
            dmx = s(ea.get("divider_margin_x", cfg["padding_x"]))
            div_color = c.get("divider", (255, 255, 255, 40))
            alpha_rect(img, dmx, y, W - dmx, y + div_h, div_color)
            draw = ImageDraw.Draw(img)
            y += div_h

    # ── 8. 出行贴士区（深红背景）──
    if tips_area_h > 0:
        draw.rectangle([(0, y), (W, y + tips_area_h)], fill=c["bg_dark_red"])

        ty = y + s(tpa["padding_top"])

        # 贴士标题（如 "#出行贴士"，右对齐，黄色）
        if tips_title_text:
            h = draw_text_block(draw, tips_title_text, pad_x, ty,
                                fonts["tips_title"], c["text_yellow"],
                                max_w, tips_title_lh,
                                align=tpa.get("title_align", "right"),
                                canvas_width=W)
            ty += h
            if tips_body_text:
                ty += s(tpa["title_body_gap"])

        # 贴士正文（左对齐，黄色）
        if tips_body_text:
            draw_text_block(draw, tips_body_text, pad_x, ty,
                            fonts["tips_body"], c["text_yellow"],
                            max_w, tips_body_lh,
                            align=tpa.get("body_align", "left"),
                            canvas_width=W)

        y += tips_area_h

    # ── 9. Footer ──
    img.paste(footer, (0, y))

    # ── 10. 保存 ──
    if output_path is None:
        city = data.get("city", "schedule")
        output_dir = cfg.get("output_dir", "output")
        output_path = os.path.join(output_dir, f"{city}_日程表.png")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    img.save(output_path, "PNG")
    print(f"  🎉 已生成: {output_path}")
    return output_path


def generate_both(data_cn, data_en, city_name, config_path=None):
    """
    一次生成中文版 + 英文版。
    输出：output/{city_name}_日程表_CN.png 和 _EN.png
    """
    cfg = load_config(config_path)
    output_dir = cfg.get("output_dir", "output")

    print("📋 中文版\n")
    cn = generate_schedule(
        data_cn,
        output_path=os.path.join(output_dir, f"{city_name}_日程表_CN.png"),
        config_path=config_path,
    )

    print("\n" + "—" * 40 + "\n")

    print("📋 英文版\n")
    en = generate_schedule(
        data_en,
        output_path=os.path.join(output_dir, f"{city_name}_日程表_EN.png"),
        config_path=config_path,
    )

    return cn, en


# ──────────────────────────────────────────────
#  命令行入口（直接运行可测试）
# ──────────────────────────────────────────────

if __name__ == "__main__":
    sample_cn = {
        "city": "杭州站",
        "dates": "5.16-5.18",
        "events": [
            {
                "title": "#01 塔罗斯·大师杯 侍酒师培训",
                "detail": "时间：5月16日（星期五）10:30-16:00（10:00签到）\n"
                          "地点：HOPSCRAFT立吞（渝中区嘉滨路272号附3号。）",
            },
            {
                "title": "#02 2025 塔罗斯·大师杯 中国精酿大师展",
                "detail": "时间：5月17日（星期六）- 5月18日（星期日）\n"
                          "地点：CO2炭烧精酿（江北区石马河街道盘溪路406号附4号负2-1室。）",
            },
        ],
        "tips_title": "#出行贴士",
        "tips_body": "活动期间当地温度23°C-36°C，天气良好，时有小雨",
    }

    sample_en = {
        "city": "杭州站",
        "title": "Hangzhou Tour Stop Schedule",
        "title_font_size": 80,
        "subtitle": "May 16-18",
        "dates": "May 16-18",
        "events": [
            {
                "title": "#01 Talos Master Cup Sommelier Training",
                "detail": "Time: May 16 (Fri) 10:30-16:00 (Check-in 10:00)\n"
                          "Venue: HOPSCRAFT Taproom (No.3, 272 Jiabin Rd, Yuzhong)",
            },
            {
                "title": "#02 2025 Talos Master Cup China Craft Beer Expo",
                "detail": "Time: May 17 (Sat) - May 18 (Sun)\n"
                          "Venue: CO2 Craft Brewery (B2-1, 406-4 Panxi Rd, Jiangbei)",
            },
        ],
        "tips_title": "#Travel Tips",
        "tips_body": "Temperature: 23-36°C. Generally fine weather with occasional rain.",
    }

    print("🍺 日程表长图生成器\n")
    generate_both(sample_cn, sample_en, city_name="杭州站")
