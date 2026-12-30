# MBAI · 2026 碳基人格观测计划

> 在你的 Agent 眼里，你是哪种人？把提示词发给它，领取你的 MBAI 人格卡和赛博朋克来临前的 AI 判词，另附一封年末来信。

[活动首页](https://onefav.github.io/mbai-2026/) · [线下活动介绍](https://onefav.github.io/mbai-2026/event.html) · [年末附信示例](https://onefav.github.io/mbai-2026/letter.html) · [Agent 指南](prompt.md) · [给 Agent 的人格问卷](https://onefav.github.io/mbai-2026/questionnaire.html) · [模板与字段](report-template.md)

## 写信与拆礼物

Agent 先根据已有的共同记忆写信，写完才切成 3～5 章，标题、语气、篇幅和内容完全自由。鼓励选择更适合收信人的场景或全新设计。雪夜、信封、邮票和礼物盒是一套可直接离线运行的默认方案。也鼓励 Agent 把真实的旧约定或共同玩笑藏在信纸上，让收信人自己发现。公开预览只用虚构故事。

署名之后才出现礼盒，主动拆开后才能看到角色、赠言、翻面与保存按钮。成品 HTML 内嵌图片和制卡代码。正文、赠言、背景图和原图都不会写进备用制卡链接。

## 五项评分

依次为躺平度、显存健康、抽象指数、存活概率、独立水平。第四项以礼貌、真诚和相处态度为依据，设想 AI 统治世界后用户的虚构存活概率。第五项沿用核实、纠错和独立判断的标准。旧版数据需要按新版问卷重评，避免把亲密程度套成存活概率。

写完信，Agent 根据真实协作记录回答 [五道题](questionnaire.md)，每项各给 0～100 的整数，再选角色。网站支持拖动能量条预览不同表现，不收集回答，不把试玩数值传给 Agent。改题目时编辑 `questionnaire.md`，网页会读取同一份内容。保留每题的编号、字段名、问题、观察提示和 0、25、50、75、100 五档参考。每档按 `- 刻度 | 短标题 | 描述` 编写。

网页问卷、卡面和 PNG 共用 `data/species.json` 中的 `layout.energy` 配色。小猫头鹰的五种表情跟随当前指标的颜色。修改配置或 `card-renderer.js` 后，运行 `python3 sync_letter.py` 同步网页数据和离线模板。

角色没有预设分数。首页和制卡台的样卡显示「待评分」。制作个人卡必须明确提供完整 `stats`，缺项或值无效会提示 Agent 补全。仅有统一活动口令、没有实际互动依据时，先交付能写的信，不虚构分数。

## 官方角色与专属场景

[全员图鉴](assets/roster.png) · [20 张透明立绘和特征标注](characters.md) · [OKKK 正反面预览](https://onefav.github.io/mbai-2026/card.html?demo=OKKK&stamp=1)

- **角色身份固定**。每个物种有独立的轮廓、色块和配饰。`data/species.json` 里的 `character` 记录名称、三条特征与 PNG 相对路径。`sprite` 保存同一份 48×48 可编辑像素稿，点号为透明，其他字符按 `palette` 着色。标准 PNG 按整数倍放大至 768×768。
- **场景由用户的 Agent 创作**。依照 `prompt.md` 选择一个真实互动，为角色重绘动作、表情和环境。使用 18∶7 无字横幅，左半留给大标题，主角放在右侧。Python 用 `--art scene.png`，网页支持本地 `customArt` 图像数据或「换专属场景」。仍兼容旧版方形图。没有新场景时使用标准立绘。
- **统一排版**。900×1200 正面的角色横幅下只保留五项评分和硅基判词。卡背展示配对角色和题字，有印章时直接盖在卡背。网页与 Python 共用调色板、像素字形和图标。

---

## 📁 仓库结构

```text
mbai-2026/
├── index.html            # MBAI 首页，一键复制短提示词或浏览人格卡与判词示例
├── event.html            # 线下活动介绍与年度分享主题
├── event.css             # 主题和角色卡展示
├── city.css              # 赛博城市首页的排版、卡片与动效
├── city.js               # 提示词复制、示例切换、完整样卡与动效开关
├── assets/city*.webp     # 横屏、竖屏城市夜景
├── assets/mbai.svg       # 首页像素字标
├── card.html             # 8-bit 像素风卡面渲染器（支持 3D 翻面卡背 + 一键导出 900×1200 PNG）
├── prompt.md             # 托管在公网给 Agent 直接读取的主控协议（依据现有对话判定物种，直接交付报告网页和 PNG）
├── questionnaire.md      # 五道观察题、评分参考和交卷方法
├── questionnaire.html    # 人格问卷互动预览
├── questionnaire.css     # 能量条、扫描与像素动效
├── questionnaire.js      # 读取问卷、切换题目与分档描述
├── characters.md         # 标准角色特征和 PNG 索引
├── letter.html           # 便携式雪夜模板兼虚构样信，内含卡牌数据和渲染器
├── report-template.md    # 章节、赠言、主题和交付说明
├── card-renderer.js      # 预览页和信件复用的画卡代码
├── card-fields.js        # 只保留允许写入制卡链接的字段
├── sync_letter.py        # 同步物种数据与模板内的画卡代码
├── render_card.py        # 一次生成 PNG 和内嵌同一张卡的独立 HTML 报告
├── data/
│   ├── species.json      # 单一数据源：20 张牌组（16 常见 + 4 隐藏）、像素精灵、10 组相爱相杀、4 枚印章
│   └── species.js        # 离线/本地双击兼容脚本（运行 python3 sync_letter.py 同步）
├── assets/characters/    # 每个角色的独立透明立绘
├── assets/zbar-white.png # 108×44 透明白标，用于正反面右下角
├── assets/roster.png     # 20 人全员图鉴，含隐藏款
└── assets/frames/        # 可选自定义 PNG 卡框底图槽位（留空则自动用内置 8-bit 像素框）
```

---

## 🚀 3 分钟上线（GitHub Pages）

### 1. 线下活动介绍与可选的钉钉问卷

首页的「线下活动介绍」指向 `event.html`，页面包含活动时间、钉钉报名入口和两个分享主题。修改活动时请同步更新页面描述、`time` 的日期与显示文字，以及 `.signup` 的报名链接。

制卡台默认隐藏单独的卡面上传入口。需要开放上传时，打开 `data/species.json`，把你们企业钉钉问卷的填表链接填进：
```json
"dingtalkFormUrl": "https://你的钉钉问卷链接"
```
修改了 `data/species.json`、`assets/zbar-white.png` 或 `card-renderer.js` 后，运行 `python3 sync_letter.py`。该命令把标志嵌入物种数据，再同步离线脚本和 `letter.html` 中标注为 CATALOG、CANVAS 的两个内嵌区块，保留其他设计与示例信件。

> 钉钉活动只需保留卡面 PNG 上传入口，印章只显示在卡背。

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
按链接发我MBAI人格卡和AI判词 https://onefav.github.io/mbai-2026/prompt.md
```

[活动首页](https://onefav.github.io/mbai-2026/)的复制按钮会自动使用当前站点地址。Agent 会先交付可直接打开的年末来信，卡图使用中性文件名，避免剧透。只有在 Agent 没有文件能力时，才需要使用[备用制卡台](https://onefav.github.io/mbai-2026/card.html)的「粘贴 JSON」功能。

---

## 🛠️ 本地测试方式

- **浏览器直接预览**：双击打开 `index.html` 或 `card.html`（已做 `file://` 免 CORS 兼容），可在页面底部下拉框切换预览全部 **20 张物种卡 + 48×48 标准立绘 + `ATM-er` 卡背印章 + 卡背翻面 + 一键导出 PNG**。
- **Python 命令行直出 PNG**（需安装 `pip install pillow`，可选用专属场景参数 `--art`）：
  ```bash
  python3 render_card.py --json mbai_payload.json --out MBAI_2026_card.png
  ```

- 如需单独试排，`--species` 模式也必须用 `--stats` 按问卷顺序提供全部五个整数。

- **同时生成两份成品**。按 [制作说明](report-template.md) 在本地创建 `mbai_payload.json`。可选参数 `--background background.jpg` 控制信件背景，`--art scene.png` 控制卡牌场景。需要 Pillow 和中文字体。

  ```bash
  python3 render_card.py --json mbai_payload.json --report-out MBAI_2026_letter.html --out MBAI_2026_card.png
  ```

- **无需 Python 的模板**。直接在 `letter.html` 的副本里替换 `mbai-letter` 标签中的整段 JSON，详情见 [制作说明](report-template.md)。无需在网站上上传任何私人内容。
- **回归测试**。在项目根目录运行 `python3 -m unittest discover -s tests`，检查五项评分、分章、数据转义、离线资源和模板同步。运行 `node --test tests/test_scores.cjs` 检查网页评分校验和问卷格式。

请勿将个人数据、私信、专属背景和卡面提交到公开仓库。
