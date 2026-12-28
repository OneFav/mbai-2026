# MBAI · 2026 碳基人格观测计划

> 把一句话连同链接发给能读网页、生成文件的 Agent，它会根据已有对话和可用记忆，在同一条回复中直接交付《2026 人机年终报告》网页与可单独下载的 900×1200 像素物种卡 PNG。

## 官方角色与专属场景

[全员图鉴](assets/roster.png) · [20 张透明立绘和特征标注](characters.md) · [OJBK 正反面预览](https://onefav.github.io/mbai-2026/card.html?demo=OJBK&stamp=1)

- **角色身份固定**。每个物种有独立的轮廓、色块和配饰。`data/species.json` 里的 `character` 记录名称、三条特征与 PNG 相对路径。`sprite` 保存同一份 48×48 可编辑像素稿，点号为透明，其他字符按 `palette` 着色。标准 PNG 按整数倍放大至 768×768。
- **场景由用户的 Agent 创作**。依照 `prompt.md` 选择一个真实互动，为角色重绘动作、表情和环境。使用 18∶7 无字横幅，左半留给大标题，主角放在右侧。Python 用 `--art scene.png`，网页支持本地 `customArt` 图像数据或「换专属场景」。仍兼容旧版方形图。没有新场景时使用标准立绘。
- **统一排版**。900×1200 正面保留大幅横图、像素代号、分段属性条和大字正文，卡背展示配对角色及印章说明。网页与 Python 共用调色板、像素字形和图标。

---

## 📁 仓库结构

```text
mbai-2026/
├── index.html            # 活动首页：一键复制短 Prompt + JSON 兜底制卡台 + 20 物种图鉴墙
├── card.html             # 8-bit 像素风卡面渲染器（支持 3D 翻面卡背 + 一键导出 900×1200 PNG）
├── prompt.md             # 托管在公网给 Agent 直接读取的主控协议（依据现有对话判定物种，直接交付报告网页和 PNG）
├── characters.md         # 标准角色特征和 PNG 索引
├── report-template.md    # 网易云音乐风格《2026 人机年终报告》模版（含无记忆/无时间戳诚实兜底规则）
├── render_card.py        # 一次生成 PNG 和内嵌同一张卡的独立 HTML 报告
├── data/
│   ├── species.json      # 单一数据源：20 张牌组（16 常见 + 4 隐藏）、像素精灵、10 组相爱相杀、4 枚印章
│   └── species.js        # 离线/本地双击兼容脚本（修改 species.json 后重新同步即可）
├── assets/characters/    # 每个角色的独立透明立绘
├── assets/roster.png     # 20 人全员图鉴，含隐藏款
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
> 钉钉活动只需保留卡面 PNG 上传入口，物种和印章已印在卡面上。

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

- **浏览器直接预览**：双击打开 `index.html` 或 `card.html`（已做 `file://` 免 CORS 兼容），可在页面底部下拉框切换预览全部 **20 张物种卡 + 48×48 标准立绘 + `ATM-er` 红色印章 + 卡背翻面 + 一键导出 PNG**。
- **Python 命令行直出 PNG**（需安装 `pip install pillow`，可选用专属场景参数 `--art`）：
  ```bash
  python3 render_card.py --species KING --stamp ATM-er --out MBAI_2026_KING.png
  ```

- **同时生成两份成品**。按 `prompt.md` 填写 `mbai_payload.json`，其中 `report` 应按 `report-template.md` 的顺序包含五段正文。安装 Pillow 并确保有中文字体，运行以下命令。

  ```bash
  python3 render_card.py --json mbai_payload.json --report-out MBAI_2026_report.html
  ```

  将生成的 HTML 和 PNG 分别附在同一条回复里。HTML 内嵌原图，可离线阅读。请勿将用户的个人数据、报告或卡面提交到公开仓库。
