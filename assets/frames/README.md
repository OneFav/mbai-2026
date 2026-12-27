# 自定义 PNG 卡框底图模版槽位（可选）

本目录用于放置自定义设计的 **900 × 1200 px 透明 PNG 卡框底图**（`RGBA`）。

- 如果本目录为空：`card.html` 和 `render_card.py` 会自动使用内置的 **8-bit 阶梯像素框 + 阵营配色 / SSR 鎏金 / UR 虹彩边框**，开箱即用。
- 如果你想叠加自己画的 PNG 卡框，只需按以下文件名放入本目录，并在 `data/species.json` 中将 `"useCustomFrames"` 改为 `true`（再同步 `species.js`），网页和 Python 脚本即会自动识别叠加：
  - `camp1.png` — 阵营 1（大变局时间线派）
  - `camp2.png` — 阵营 2（碳基硬件缺陷派）
  - `camp3.png` — 阵营 3（抽象甲方与工程整活派）
  - `camp4.png` — 阵营 4（2026 赛博生活与工位生态派）
  - `ssr.png` — SSR 隐藏款（`MUM` / `404` / `THAN-K`）
  - `ur.png` — UR 0.1% 传说款（`SOTA-Human`）

> 建议保留 `x: 48..852, y: 48..1152` 内部排版安全区为透明，仅在外框、四角装饰和水印处绘制像素边框纹理。
