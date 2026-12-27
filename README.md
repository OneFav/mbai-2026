# MBAI · 2026 碳基人格观测计划

> **让你的 AI 替你写一份音乐风格《2026 人机年终报告》，再当场发一张 8-bit 像素风碳基物种卡 PNG，上传企业钉钉问卷参与活动！**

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
请访问 https://<你的用户名>.github.io/mbai-2026/prompt.md，严格按其中的规则与模版，结合你对我的历史记忆完成《2026 MBAI 人机年终报告》并生成我的像素风实体卡面 PNG 文件。
请先静默初筛，只针对看不清的盲区直接弹窗（或用 3～4 道极简选择题）向我提问，绝不要提前剧透结果。
```

---

## 🛠️ 本地测试方式

- **浏览器直接预览**：双击打开 `index.html` 或 `card.html`（已做 `file://` 免 CORS 兼容），可在页面底部下拉框切换预览全部 **20 张物种卡 + 16×16 像素精灵 + `ATM-er` 红色印章 + 卡背翻面 + 一键导出 PNG**。
- **Python 命令行直出 PNG**（需安装 `pip install pillow`）：
  ```bash
  python3 render_card.py --species KING --stamp ATM-er --out MBAI_2026_KING.png
  ```
