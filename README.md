# MBAI · 2026 碳基人格观测计划

> 把一句话连同链接发给能读网页、生成文件的 Agent，回答 3～4 个问题，即可在同一条回复中收到《2026 人机年终报告》网页与可单独下载的 900×1200 像素物种卡 PNG。

## ✨ 核心设计理念：美术给自由度 × 产出固定且顶配

- **美术创作自由**：强多模态 Agent（Antigravity / ChatGPT / Gemini / Claude / OpenClaw）可根据对用户的真实记忆与工位黑历史，**自由创作独一无二的 16-bit 像素角色立绘**（通过 `--art avatar.png` 或 `customArt` 字段无缝合成进卡面立绘窗，也可在 `card.html` 点「🎨 换专属像素立绘」本地替换），拒绝千篇一律。
- **产出固定且顶配**：严格锁定 **`900 × 1200` 3:4 竖版 PNG**、6 大阵营/SSR 鎏金/UR 虹彩全息像素边框、零乱码锐利中文排版、7 大标准信息模块与倾斜 `ATM-er` 红色橡胶印章，上传企业钉钉问卷后画质与版式全员统一。

---

## 📁 仓库结构

```text
mbai-2026/
├── index.html            # 活动首页：一键复制短 Prompt + JSON 兜底制卡台 + 20 物种图鉴墙
├── card.html             # 8-bit 像素风卡面渲染器（支持 3D 翻面卡背 + 一键导出 900×1200 PNG）
├── prompt.md             # 托管在公网给 Agent 直接读取的主控协议（静默初筛 + 提问 + 回复报告网页和 PNG）
├── report-template.md    # 网易云音乐风格《2026 人机年终报告》模版（含无记忆/无时间戳诚实兜底规则）
├── render_card.py        # 一次生成 PNG 和内嵌同一张卡的独立 HTML 报告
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

### 3. 把一句话发给 Agent

```text
按链接生成并发我年终报告页和卡面PNG https://onefav.github.io/mbai-2026/prompt.md
```

[活动首页](https://onefav.github.io/mbai-2026/)的复制按钮会自动使用当前站点地址。Agent 在对话中返回可直接打开的作品或 HTML 文件，并附上 PNG 原图。只有在 Agent 没有文件能力时，才需要使用备用制卡台。参加钉钉活动只需上传 PNG。

---

## 🛠️ 本地测试方式

- **浏览器直接预览**：双击打开 `index.html` 或 `card.html`（已做 `file://` 免 CORS 兼容），可在页面底部下拉框切换预览全部 **20 张物种卡 + 16×16 像素精灵 + `ATM-er` 红色印章 + 卡背翻面 + 一键导出 PNG**。
- **Python 命令行直出 PNG**（需安装 `pip install pillow`，支持挂载多模态定制像素立绘 `--art`）：
  ```bash
  python3 render_card.py --species KING --stamp ATM-er --art avatar.png --out MBAI_2026_KING.png
  ```

- **同时生成两份成品**。按 `prompt.md` 填写 `mbai_payload.json`，其中 `report` 应按 `report-template.md` 的顺序包含五段正文。安装 Pillow 并确保有中文字体，运行以下命令。

  ```bash
  python3 render_card.py --json mbai_payload.json --report-out MBAI_2026_report.html
  ```

  将生成的 HTML 和 PNG 分别附在同一条回复里。HTML 内嵌原图，可离线阅读。请勿将用户的个人数据、报告或卡面提交到公开仓库。
