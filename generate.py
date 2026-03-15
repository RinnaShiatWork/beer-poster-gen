"""
Beer Poster Generator
=====================
根据组别（家庭酿酒 / 职业酿酒）选择对应底图，
在指定坐标上叠加日期和星期文字，输出成品海报。

用法示例：
  python generate.py --group home \
    --city_cn "分站赛 - 杭州" --city_en "Tour Stop HangZhou" \
    --comp_date "4.11 - 4.12" --comp_weekday "星期六 星期日" \
    --reg_date "3.28  18:00"  --reg_weekday "星期五" \
    --entry_date "4.4  18:00" --entry_weekday "星期五"
"""

import json
import argparse
import os
import sys
from PIL import Image, ImageDraw, ImageFont


def load_config(config_path="config.json"):
    """读取配置文件（就是那个"设计规范表"）"""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_font(font_path, font_size):
    """加载字体文件，如果找不到就用系统默认字体"""
    try:
        return ImageFont.truetype(font_path, font_size)
    except OSError:
        print(f"  ⚠ 找不到字体文件: {font_path}，将使用系统默认字体")
        return ImageFont.load_default()


def draw_text_aligned(draw, text, x, y, font, color, align="left"):
    """
    在指定坐标画文字，支持对齐方式。
    - left:   x 是文字左边缘（默认）
    - center: x 是文字中心点
    - right:  x 是文字右边缘
    """
    if align == "center":
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        x = x - text_width // 2
    elif align == "right":
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        x = x - text_width

    draw.text((x, y), text, fill=color, font=font)


def draw_weekday_text(draw, text, x, y, font, color, align, line_spacing):
    """
    画星期文字，如果包含多个星期（用空格分隔），自动折行。
    比如 "星期六 星期日" → 第一行 "星期六"，第二行 "星期日"
    """
    parts = text.split()

    if len(parts) <= 1:
        # 只有一个星期，正常画
        draw_text_aligned(draw, text, x, y, font, color, align)
    else:
        # 多个星期，逐行画
        for i, part in enumerate(parts):
            line_y = y + i * line_spacing
            draw_text_aligned(draw, part, x, line_y, font, color, align)


def generate_poster(group, text_data, config_path="config.json"):
    """
    生成海报的主函数。

    参数：
      group:     "home"（家庭酿酒组）或 "pro"（职业酿酒组）
      text_data: 字典，key 是字段名，value 是要显示的文字
      config_path: 配置文件路径
    """
    # --- 第 1 步：读取配置 ---
    config = load_config(config_path)
    scale = config.get("scale", 1)

    # --- 第 2 步：根据组别选底图 ---
    templates = config["templates"]
    if group not in templates:
        print(f"❌ 未知组别: {group}")
        print(f"   可选: {', '.join(templates.keys())}")
        sys.exit(1)

    template_path = templates[group]
    if not os.path.exists(template_path):
        print(f"❌ 找不到底图: {template_path}")
        print(f"   请从 Figma 导出对应组别的底图，放到 assets/ 文件夹")
        sys.exit(1)

    group_label = "家庭酿酒组" if group == "home" else "职业酿酒组"
    print(f"  📋 组别: {group_label}")
    print(f"  🖼  底图: {template_path}")
    if scale != 1:
        print(f"  🔍 缩放: {scale}x（坐标和字号自动乘以 {scale}）")
    print()

    image = Image.open(template_path).convert("RGBA")
    draw = ImageDraw.Draw(image)

    # --- 第 3 步：加载字体 ---
    fonts_config = config.get("fonts", {})
    font_cache = {}

    # --- 第 4 步：逐个文字图层叠加 ---
    for field in config["fields"]:
        name = field["name"]

        # 如果用户没有传入这个字段的文字，就跳过
        if name not in text_data or text_data[name] is None:
            desc = field.get("_描述", name)
            print(f"  ⏭ 跳过 [{desc}]（未提供内容）")
            continue

        text = text_data[name]

        # 坐标和字号乘以 scale 倍数
        x = int(field["x"] * scale)
        y = int(field["y"] * scale)
        font_size = int(field["font_size"] * scale)
        color = tuple(field["color"])
        align = field.get("align", "left")

        # 查找字体路径：字段指定的字体名 → fonts 配置表里查
        font_key = field.get("font", "")
        font_path = fonts_config.get(font_key, font_key)

        # 用缓存避免重复加载同一个字体
        cache_key = (font_path, font_size)
        if cache_key not in font_cache:
            font_cache[cache_key] = load_font(font_path, font_size)
        font = font_cache[cache_key]

        # 星期字段特殊处理：多个星期自动折行
        if "weekday" in name:
            line_spacing = int(font_size * 1.4)
            draw_weekday_text(draw, text, x, y, font, color, align, line_spacing)
        else:
            draw_text_aligned(draw, text, x, y, font, color, align)

        desc = field.get("_描述", name)
        print(f"  ✅ [{desc}] = \"{text}\" → ({x}, {y}), 字号{font_size}")

    # --- 第 5 步：保存输出 ---
    output_dir = config.get("output_dir", "output")
    os.makedirs(output_dir, exist_ok=True)

    # 文件名：组别 + 城市 + 比赛日期
    parts = [group]
    if text_data.get("city_cn"):
        parts.append(text_data["city_cn"])
    if text_data.get("comp_date"):
        date_str = text_data["comp_date"].replace(" ", "").replace("/", "-")
        parts.append(date_str)
    filename = "_".join(parts)
    filename = filename.replace(" ", "_")

    output_path = os.path.join(output_dir, f"{filename}.png")
    image.save(output_path, "PNG")
    print(f"\n🎉 海报已生成: {output_path}")
    return output_path


def main():
    config = load_config()
    field_names = [f["name"] for f in config["fields"]]

    parser = argparse.ArgumentParser(
        description="Beer Poster Generator — 啤酒海报自动生成工具"
    )

    # 组别参数（必填）
    parser.add_argument(
        "--group",
        type=str,
        required=True,
        choices=["home", "pro", "both"],
        help="组别: home = 家庭酿酒组, pro = 职业酿酒组, both = 两组都生成"
    )

    # 根据 config.json 里的字段自动创建命令行参数
    for field in config["fields"]:
        name = field["name"]
        desc = field.get("_描述", name)
        parser.add_argument(f"--{name}", type=str, default=None, help=desc)

    parser.add_argument(
        "--config", type=str, default="config.json", help="配置文件路径"
    )

    args = parser.parse_args()

    # 把命令行参数整理成字典
    text_data = {}
    for name in field_names:
        text_data[name] = getattr(args, name, None)

    print("🍺 Beer Poster Generator 启动\n")

    if args.group == "both":
        generate_poster("home", text_data, config_path=args.config)
        print("\n" + "—" * 40 + "\n")
        generate_poster("pro", text_data, config_path=args.config)
    else:
        generate_poster(args.group, text_data, config_path=args.config)


if __name__ == "__main__":
    main()
