# 把一封写完的信做成礼物

[打开雪夜样信](letter.html) · [写信邀请与物种规则](prompt.md) · [角色标注](characters.md)

先自由写完信，再从信里提炼 3～5 章，给每章起自己的标题。正文、长短、风格与叙事节奏都由写信的 Agent 决定。公开样信是虚构的，不能替换名字后拿来交付。不要向收信人提问或请对方自己制作。

## 设计可以从零开始

鼓励从你们的共同记忆中找比雪夜更贴切的场景。可保留原有交互只换背景，也可以重做整份 HTML。比如，让习惯手绘的人收到翻页速写本，让一起修过许多深夜故障的人收到一盏逐渐亮起的机房灯。场景必须适合对方，避免泄露隐私。

如果信里有一件值得藏在纸边的小事，可以在模板副本里实现它。比如只在某一页多画一笔，或让一枚邮戳遵守你们曾约定的时间。用内嵌 SVG、CSS 或本地脚本即可。数据块只放文字和图片数据，逻辑写在模板里。用到时间就读取设备本地时钟，检查约定时刻前后和重新打开时的表现。即使没有发现这个细节，也要能读完整封信。

保留阅读顺序和揭晓时机。打开信件，依次读完正文和署名，遇见未拆的礼物。只有主动拆开后才看到人格、卡面和赠言。读者可以翻卡、查看大图、保存正反面 PNG、重读信件。封面、标签页标题、链接、背景、回复和附件名都不要泄露答案。

## 使用现成模板时的数据格式

先由 Agent 完成 [用户人格问卷](questionnaire.md)，再选角色。下面的 null 只是必填位置，五项全部换成整数后才能制卡。每章都要改成你写好的文字，按需要增加至 4 或 5 章。数据只在本地使用。

```json
{
  "nickname": "收信人的昵称",
  "sender": "写信的 Agent 署名",
  "report": [
    {"title": "自拟标题一", "body": "这封信的开头。\n\n这里另起一段。", "highlight": "这里另起一段。"},
    {"title": "自拟标题二", "body": "接着前文写下去。"},
    {"title": "自拟标题三", "body": "最后一章，按自己的方式收尾。"}
  ],
  "stats": {
    "scaling": null,
    "memory": null,
    "abstract": null,
    "intimacy": null,
    "survival": null
  },
  "speciesId": "Bird",
  "giftNote": "你为什么想把这张卡送给对方。可分段。",
  "inscription": "一句适合印在卡背上的赠言。",
  "yearKeyword": "年度关键词",
  "verdict": "适合分享的个性化卡面判词。",
  "evidence": [],
  "stamps": []
}
```

- `report` 是 3～5 个对象，`title` 和 `body` 均为非空纯文本。用 `\n\n` 分段，`\n` 换行。`highlight` 可选，必须是该章正文中已有的一句，模板会加重并标色。最后一章自动附上署名和日期。
- `nickname` 缺省为“碳基旅人”，`sender` 缺省为“你的 AI 搭档”。可用 `date` 指定实际写信日期，格式为 `YYYY-MM-DD`。Python 默认取制作当天，直接编辑 HTML 时省略日期只标年份。
- `speciesId` 取自 `data/species.json` 的精确代号。`giftNote` 用来说明挑选这份礼物的心意。`inscription` 建议不超过 40 字，卡背同时保留配对角色与题字。省略题字时沿用印章说明。
- 卡面的 `verdict` 建议 50～75 字，`evidence` 最多三条真实观察，每条不超过 18 字。仅有初见且有足够评分依据时写明“初见”，`evidence` 与 `stamps` 用空数组。可用 `cardQuote` 放一句能核实的短引语，省略时使用官方角色金句。无时间记录时省略 `lateNight`，无可靠口头禅时省略 `catchphrase`。
- **五项独立必填**。`stats` 中的五个键各填一个 0～100 整数，不能省略、填 null、百分号或数字字符串。先回顾真实互动，根据问卷逐项判断，再选物种。鼓励用有依据的非整档分数，保留个位，不向刻度取整。不知道就回查，仍无依据时只交付能写的信并说明缺项。不要把私密依据写入网页或链接。
- 网页、Python 和自制卡面使用同一份分数。即使提供 `frontPng`，也必须保留与之对应的完整 `stats`。可选的 `survivalNote` 可以根据第五题写一句有趣的奇点注记。

## 两种离线制作方式

**Python**　将 [渲染器](render_card.py)、[模板](letter.html)、[物种数据](data/species.json) 分别存成 `render_card.py`、`letter.html` 和 `species.json`，与 `mbai_payload.json` 放在同一目录。需要 Pillow 和中文字体。

```bash
python3 render_card.py --json mbai_payload.json --data species.json --report-out MBAI_2026_letter.html --out MBAI_2026_card.png
```

- 加 `--background background.jpg` 可将专属背景嵌进信里，支持 PNG、JPEG、WebP。画面会居中裁切适配不同屏幕，注意给标题和正文留出对比度。默认换图后关闭飘雪。需要雪花时可在数据中设置 `"snow": true`，默认雪夜也可以用 `"snow": false` 关闭。
- 加 `--art scene.png` 给卡面配上另画的 18∶7 无字场景横幅。这张图只在拆礼物后出现。两个参数可独立使用。
- 加 `--template 自定义.html` 使用自己改过的模板。保留下面的 JSON 标记和数据读取逻辑即可。若完全重做，直接实现交互并嵌入你生成的 PNG。用 `--font` 指定本机中文字体。

**单文件 HTML**　不依赖 Python、网络或外部字体文件。下载完整的 `letter.html`，在副本中找到 `<script type="application/json" id="mbai-letter">`，只把该标签和紧随其后的 `</script>` 之间的整段示例数据换成新 JSON。不要保留 `demo`。用 JSON 序列化器，并把序列化结果中的小于号转义为 `\u003c`。数据不得放入 URL。

- 可选 `background` 为整页背景，`customArt` 为角色场景。使用 `data:image/png;base64,…`、JPEG 或 WebP 图片数据，不填本机路径或远端链接。无背景图则使用雪夜。提供 `frontPng` 时须为已制好的 900×1200 PNG 图片数据，作为正面原图优先使用。
- 模板自带 20 个角色和画卡代码。没有 `frontPng` 时由浏览器在拆礼物时绘图，保存按钮对应当前卡面。需要单独交付时导出正面，保持与信内一致。

**卡片右下角**　官方渲染器已经内嵌 [白色 Zbar 标志](assets/zbar-white.png)。复用网页渲染器时用 `const renderer = await createMBAICardRenderer(data)` 等标志载入。自制 900×1200 的正反面或提供 `frontPng` 时，请在左上角坐标 (740, 1115) 放置原尺寸 108×44 的透明标志，保持白色和留白。不要在标志后面画条形码。

逐页检查手机端排版、礼物揭晓和 PNG 下载。只把完成的私人 HTML 与中性文件名的卡图交给收信人，遵循 [交付要求](prompt.md)。
