"""
Cover Image Generator
=====================
生成公众号封面图。

三种模式（自动判断）：
  1. 只有中文         → 大字居中
  2. 中文 + 英文      → 两行叠起来，整体居中
  3. 中文 + 英文 + 日期 → 三行叠起来，整体居中

数据格式：
  data = {
      "cn":   "杭州站",          # 必填
      "en":   "HANGZHOU",        # 可选
      "date": "4.9 - 4.12",     # 可选
  }

用法：
  from templates.cover.generate_cover import generate_cover
  generate_cover({"cn": "杭州站"})
  generate_cover({"cn": "杭州站", "en": "HANGZHOU", "date": "4.9 - 4.12"})
"""

import json
import os
from PIL import Image, ImageDraw, ImageFont


# ──────────────────────────────────────────────
#  工具函数
# ──────────────────────────────────────────────

def load_config(config_path=None):
    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "config.json"
        )
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_font(font_path, font_size):
    try:
        return ImageFont.truetype(font_path, font_size)
    except OSError:
        print(f"  ⚠ 找不到字体: {font_path}，用系统默认")
        return ImageFont.load_default()


def text_size(text, font):
    """返回文字的 (宽, 高)"""
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


# ──────────────────────────────────────────────
#  主函数
# ──────────────────────────────────────────────

def generate_cover(data, output_path=None, config_path=None):
    """
    生成公众号封面图。

    data 字段：
      cn   : str  中文文字（必填）
      en   : str  英文文字（可选）
      date : str  日期文字（可选）
    """
    cfg = load_config(config_path)
    scale = cfg.get("scale", 1)

    def s(v):
        return int(v * scale)

    # 加载底图
    img = Image.open(cfg["template"]).convert("RGBA")
    draw = ImageDraw.Draw(img)
    W, H = img.size

    # 加载字体（已乘 scale）
    fs = {k: s(v) for k, v in cfg["font_sizes"].items()}
    fonts = {}
    for key, path in cfg["fonts"].items():
        fonts[key] = load_font(path, fs[key])

    # 颜色
    colors = {k: tuple(v) for k, v in cfg["colors"].items()}

    # 文字居中区域（已乘 scale）
    area_top = s(cfg["text_area"]["top"])
    area_bottom = s(cfg["text_area"]["bottom"])
    area_center_y = (area_top + area_bottom) // 2

    # 间距（已乘 scale）
    gap_cn_en = s(cfg["gaps"]["cn_en"])
    gap_en_date = s(cfg["gaps"]["en_date"])

    # ── 确定要画哪些内容 ──
    cn_text = data.get("cn", "")
    en_text = data.get("en", "")
    date_text = data.get("date", "")

    if not cn_text:
        print("  ⚠ 没有提供中文文字")
        return None

    print(f"  📐 底图: {W} x {H}")

    # ── 居中组（中文 + 英文）──
    center_lines = [("cn", cn_text, fonts["cn"], colors["cn"])]
    if en_text:
        center_lines.append(("en", en_text, fonts["en"], colors["en"]))

    center_sizes = [text_size(t, f) for _, t, f, _ in center_lines]
    total_h = sum(h for _, h in center_sizes)
    if len(center_lines) > 1:
        total_h += gap_cn_en

    start_y = area_center_y - total_h // 2

    y = start_y
    for i, (key, text, font, color) in enumerate(center_lines):
        w, h = center_sizes[i]
        x = (W - w) // 2
        draw.text((x, y), text, fill=color, font=font)
        print(f"  ✅ [{key}] \"{text}\" → ({x}, {y})")
        y += h
        if i < len(center_lines) - 1:
            y += gap_cn_en

    # ── 日期（固定在底部）──
    if date_text:
        date_bottom = s(cfg["gaps"].get("date_bottom", 32))
        dw, dh = text_size(date_text, fonts["date"])
        dx = (W - dw) // 2
        dy = H - date_bottom - dh
        draw.text((dx, dy), date_text, fill=colors["date"], font=fonts["date"])
        print(f"  ✅ [date] \"{date_text}\" → ({dx}, {dy})  (底部固定)")

    # ── 保存 ──
    if output_path is None:
        output_dir = cfg.get("output_dir", "output")
        cn_name = data.get("cn", "cover")
        output_path = os.path.join(output_dir, f"封面_{cn_name}.png")

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    img.save(output_path, "PNG")
    print(f"  🎉 已生成: {output_path}")
    return output_path


# ──────────────────────────────────────────────
#  命令行入口（直接运行可测试三种情况）
# ──────────────────────────────────────────────

if __name__ == "__main__":
    print("🍺 公众号封面生成器\n")

    # 测试 1：只有中文
    print("── 测试 1：只有中文 ──\n")
    generate_cover({"cn": "杭州站"})

    print()

    # 测试 2：中文 + 英文
    print("── 测试 2：中文 + 英文 ──\n")
    generate_cover(
        {"cn": "杭州站", "en": "HANGZHOU"},
        output_path="output/封面_杭州站_cn_en.png",
    )

    print()

    # 测试 3：中文 + 英文 + 日期
    print("── 测试 3：中文 + 英文 + 日期 ──\n")
    generate_cover(
        {"cn": "杭州站", "en": "HANGZHOU", "date": "4.9 - 4.12"},
        output_path="output/封面_杭州站_full.png",
    )
