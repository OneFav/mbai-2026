# MBAI · 2026 碳基人格观测计划

> **让你的多模态 AI 替你写一份音乐风格《2026 人机年终报告》，自由创作专属 1-of-1 像素角色立绘，并合成固定顶配的 8-bit 实体物种卡 PNG 上传企业钉钉问卷！**

## ✨ 核心设计理念：美术给自由度 × 产出固定且顶配

- **美术创作自由**：强多模态 Agent（Antigravity / ChatGPT / Gemini / Claude / OpenClaw）可根据对用户的真实记忆与工位黑历史，**自由创作独一无二的 16-bit 像素角色立绘**（通过 `--art avatar.png` 或 `customArt` 字段无缝合成进卡面立绘窗，也可在 `card.html` 点「🎨 换专属像素立绘」本地替换），拒绝千篇一律。
- **产出固定且顶配**：严格锁定 **`900 × 1200` 3:4 竖版 PNG**、6 大阵营/SSR 鎏金/UR 虹彩全息像素边框、零乱码锐利中文排版、7 大标准信息模块与倾斜 `ATM-er` 红色橡胶印章，上传企业钉钉问卷后画质与版式全员统一。

---

## 📁 仓库结构

```text
mbai-2026/
├── index.html            # 活动首页：一键复制 3 行短 Prompt + JSON 兜底制卡台 + 20 物种图鉴墙
├── card.html             # 8-bit 像素风卡面渲染器（支持 3D 翻面卡背 + 一键导出 900×1200 PNG）
├── prompt.md             # 托管在公网给 Agent 直接读取的主控协议（静默初筛 + 弹窗盲区提问 + 出卡）
├── report-template.md    # 网易云音乐风格《2026 人机年终报告》模版（含无记忆/无时间戳诚实兜底规则）
├── render_card.py        # 给本地 Agent / ChatGPT 代码解释器用的 Python PNG 渲染脚本
├── data/
│   ├── species.json      # 单一数据源：20 张牌组（16 常见 + 4 隐藏）、像素精灵、10 组相爱相杀、4 枚印章
│   └── species.js        # 离线/本地双击兼容脚本（修改 species.json 后重新同步即可）
└── assets/frames/        # 可选自定义 PNG 卡框底图槽位（留空则自动用内置 8-bit 像素框）
```

---

## 🚀 3 分钟上线（GitHub Pages + 企业钉钉问卷）

### 1. 配置钉钉问卷链接（可选，推荐）
打开 `data/species.json`，把你们企业钉钉问卷的填表链接填进：
```json
"dingtalkFormUrl": "https://你的钉钉问卷链接"
```
然后运行一行命令同步 `data/species.js`：
```bash
python3 -c "import json; d=json.load(open('data/species.json')); open('data/species.js','w').write('window.MBAI_DATA = '+json.dumps(d,ensure_ascii=False,indent=2)+';\n')"
```
> **钉钉问卷题目建议**：
> 1. 花名 / 部门（可选匿名）
> 2. 你的 MBAI 物种（下拉单选 20 种，方便后台一键统计全司分布！）
> 3. 是否触发 `ATM-er` 等附加诊断印章（多选）
> 4. **上传你的 MBAI 像素风卡面 PNG**（图片上传题）

### 2. 推送到公开 GitHub 仓库并开启 GitHub Pages
```bash
git add .
git commit -m "feat: launch MBAI 2026 event kit"
git remote add origin https://github.com/<你的用户名>/mbai-2026.git
git push -u origin main
```
进入 GitHub 仓库 → **Settings → Pages → Source 选择 `Deploy from a branch` → Branch 选 `main` / `/ (root)` → Save**。
约 1 分钟后即可获得公网网址：`https://<你的用户名>.github.io/mbai-2026/`。

### 3. 发到钉钉群的 3 行极短 Prompt
打开你的 GitHub Pages 首页 `index.html`，会自动生成指向你站点的 **3 行短 Prompt**，直接点一键复制发到企业群里即可：
```text
请访问 https://<你的用户名>.github.io/mbai-2026/prompt.md，严格按其中的规则与模版，结合你对我的历史记忆完成《2026 MBAI 人机年终报告》，并发挥你的多模态美术实力为我交付一张顶配 900×1200 像素风实体卡面 PNG 文件。
请先静默初筛，只针对看不清的盲区直接弹窗（或用 3～4 道极简选择题）向我提问，绝不要提前剧透结果。
```

---

## 🛠️ 本地测试方式

- **浏览器直接预览**：双击打开 `index.html` 或 `card.html`（已做 `file://` 免 CORS 兼容），可在页面底部下拉框切换预览全部 **20 张物种卡 + 16×16 像素精灵 + `ATM-er` 红色印章 + 卡背翻面 + 一键导出 PNG**。
- **Python 命令行直出 PNG**（需安装 `pip install pillow`，支持挂载多模态定制像素立绘 `--art`）：
  ```bash
  python3 render_card.py --species KING --stamp ATM-er --art avatar.png --out MBAI_2026_KING.png
  ```
