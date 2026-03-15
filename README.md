# Beer Poster Generator 🍺

Talos 大师杯海报自动生成工具。
选组别 → 填日期 → 出海报，就像 Figma 里替换文字一样，但全自动。

---

## 快速开始

### 第 1 步：安装依赖

```bash
pip install Pillow
```

### 第 2 步：从 Figma 导出两张底图

你需要导出 **两个版本** 的底图模板：

| 文件名 | 对应组别 | 说明 |
|--------|----------|------|
| `template_home.png` | 家庭酿酒组 | 黄色右侧面板的版本 |
| `template_pro.png`  | 职业酿酒组 | 黑色右侧面板的版本 |

**关键：导出前，把需要替换的文字图层隐藏掉**（日期、星期、城市名），
只保留底色和固定不变的元素。然后导出 PNG，放到 `assets/` 文件夹。

### 第 3 步：放入字体

把用到的字体文件（`.ttf` 或 `.otf`）放到 `assets/fonts/`，
然后打开 `config.json`，把字体路径改成你的文件名。

### 第 4 步：在 Figma 里量坐标

选中每个要替换的文字图层，记下右侧面板里的 **X、Y、字号**，
填到 `config.json` 对应字段里。

### 第 5 步：生成海报

```bash
# 家庭酿酒组
python generate.py --group home \
  --city_cn "杭州" --city_en "HangZhou" \
  --comp_date "4.11 - 4.12" --comp_weekday "星期六 星期日" \
  --reg_date "3.28  18:00"  --reg_weekday "星期五" \
  --entry_date "4.4  18:00" --entry_weekday "星期五"

# 职业酿酒组
python generate.py --group pro \
  --city_cn "杭州" --city_en "HangZhou" \
  --comp_date "4.11 - 4.12" --comp_weekday "星期六 星期日" \
  --reg_date "3.28  18:00"  --reg_weekday "星期五" \
  --entry_date "4.4  18:00" --entry_weekday "星期五"
```

生成的海报在 `output/` 文件夹里。

---

## config.json 字段说明

| 字段名 | 对应海报上的… | 示例值 |
|--------|--------------|--------|
| `city_cn` | 分站赛 - **杭州** | `"杭州"` |
| `city_en` | Tour Stop **HangZhou** | `"HangZhou"` |
| `comp_date` | 比赛日期 | `"4.11 - 4.12"` |
| `comp_weekday` | 比赛日期的星期 | `"星期六 星期日"` |
| `reg_date` | 报名截止时间 | `"3.28  18:00"` |
| `reg_weekday` | 报名截止的星期 | `"星期五"` |
| `entry_date` | 作品接收截止日 | `"4.4  18:00"` |
| `entry_weekday` | 作品接收截止的星期 | `"星期五"` |

### 每个字段的属性

| 属性 | 含义 | 怎么量 |
|------|------|--------|
| `x` | X 坐标（像素） | Figma 右侧面板 X 值 |
| `y` | Y 坐标（像素） | Figma 右侧面板 Y 值 |
| `font_size` | 字号 | Figma 右侧面板字号 |
| `color` | 颜色 `[R,G,B]` | Figma 颜色面板 RGB 值 |
| `align` | 对齐方式 | `"left"` / `"center"` / `"right"` |
| `font` | 字体名（对应 fonts 配置表） | 自己取名 |
