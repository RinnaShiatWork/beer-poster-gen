"""
Figma Adapter — 未来 MCP 接入点
================================

这个文件目前是空的，预留给未来功能。

🔮 未来计划：
  通过 Figma MCP (Model Context Protocol) 服务器，
  让 AI 直接读取你 Figma 文件里的图层信息（坐标、字号、颜色），
  自动生成 config.json，省去手动量坐标的步骤。

📍 MCP 接入点说明：
  1. 连接 Figma API → 获取指定 Frame 里的文字图层
  2. 把 Figma 图层属性（x, y, fontSize, color）转成 config.json 格式
  3. 下载 Frame 的背景图作为 template.png
  4. 调用 generate.py 的 generate_poster() 函数生成海报

💡 使用时，这个文件会：
  - 接收 Figma 文件链接
  - 自动提取文字图层的位置信息
  - 生成 config.json
  - 触发海报生成

目前无需修改此文件，等 MCP 接入时再实现具体逻辑。
"""

# TODO: 未来在这里实现 Figma MCP 集成
# from generate import generate_poster
