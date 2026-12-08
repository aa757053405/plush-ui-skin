---
name: plush-ui-skin
display_name: "毛绒质感换肤"
description: 把网页、H5、小程序页面或单个 UI 组件改造成"真毛绒"质感——立体绒垫、毛丝外溢、包边转口、贴合轮廓的投影，配奶油色系配色与圆体字。Use when the user asks for 毛绒质感 / 毛绒风 / 绒绒的界面 / 丝绒或绒布 UI / plush UI，wants to 复刻一张毛绒风格的参考图（毛绒卡片、毛绒按钮、积雪吊牌、绒布海报），要把已有页面"换肤"成毛绒主题，或抱怨现有实现"像贴图、像磨砂、没有毛绒感"。也适用于只重做某个毛绒组件（按钮、卡片、标签、凹槽）。
---

# 毛绒质感换肤

## 什么算"真毛绒"

毛绒感不是贴一层绒毛纹理，而是四件事同时成立：

1. **立体鼓起**——素材本身有厚度，边缘往下压
2. **毛丝外溢**——轮廓不是干净的矢量边
3. **滚边/包边**——把体积收口
4. **贴合毛边的投影**——`filter: drop-shadow()`，不是 `box-shadow`

只做纹理平铺，用户一定会说"磨砂感""像贴图"——这句话是本技能的存在理由。

## 快速上手

`assets/` 里是一套已经调好的成品：`plush-theme.css`（主题）+ `img/`（9 个毛绒件）+ `demo.html`（组件样张）。
整个 `assets/` 目录拷进项目，`<link rel="stylesheet" href="plush-theme.css">`，照 `demo.html` 套类名即可出效果。
要换配色或换形态，再走下面的流程重新生成对应素材。

## 工作流

### 1. 拆组件清单

先数清页面里有哪些"体块"：外框、卡片、主标题、标签、按钮（大/小）、承载主角文字的凹槽、提示条、空态、输入框。
每个体块对应一个素材，不要试图用一张图铺满整页。

### 2. 生成素材

用 `image_gen`（`transparent: true`），提示词模板与组件尺寸表见 [references/prompts.md](references/prompts.md)。

- 一批一次生成，只改颜色词，保证质感一致
- 按钮类**按最终显示比例 ×10 生成**：显示 118×36 就生成 1180×360
- 换配色重新生成，不要用 `hue-rotate` 染色

### 3. 抠图与规整

模型给的"透明底"经常还是白底。不透明区里如果有大片近白像素，先抠图（`byted-mediakit-image` 的 `remove-image-background`，`--scene general --output-format png`），然后：

```bash
python3 scripts/fur_asset.py <下载的png> assets/img/btn_sm.webp --width 1040
```

脚本按 alpha 包围盒裁掉废边、按比例缩放、转 webp，并打印两个数：

- **裁后比例** —— 决定 CSS 里写多少 `width/height`
- **alpha 质心偏移 dy** —— 决定文字补 `padding-bottom` 还是 `padding-top`

### 4. 铺到页面上

大件用九宫格，小件用原始比例；数值与代码见 [references/components.md](references/components.md)。

三个高频错误，动手前先确认没犯：

- `border-image-repeat: round` 会在元素中轴产生接缝 → 一律 `stretch`
- 按钮宽高比与素材不一致 → 金边被压扁，必须按比例写尺寸（自适应宽度用 `aspect-ratio`）
- 用 `box-shadow` 描边 → 毛边外出现直角矩形，换 `drop-shadow`

### 5. 字体

系统黑体配毛绒件一眼假。换圆体并按页面用字裁剪：

```bash
python3 scripts/subset_font.py page.html <字体.ttf> assets/font/display.woff2
```

装饰字体只给固定文案（标题、按钮、标签、区块标题、空态）；接口返回的动态文字留在系统字体，否则会逐字回退成"半截字体"。

### 6. 验收

至少四张截图：430 / 360 / 320 三档宽度，加一张 3× 放大看按钮文字是否居中；再补加载中、空态、出错、toast 四种状态。
完整清单见 [references/components.md](references/components.md) 第七节。

## 改造已有页面时的硬约束

用户给的是能跑的页面、要的是"同样功能的新皮肤"时：

- **只改 `<style>` 与结构性标记，`<script>` 一字不改**，改完做 sha256 比对，并向用户说明"脚本与原文件一致"
- 保留所有原有 `id`、`class` 钩子（JS 按 id 取节点）
- JS 里内联写死的颜色（如 `.style.color = '#ffb3b3'`）不动 JS，用属性选择器在 CSS 层纠正：`.q[style]{color:#b3261e !important}`
- 先剥掉 `<!doctype>` 之前的杂散文本，否则页面会进入怪癖模式

## 资源

| 文件 | 何时读 |
|---|---|
| [references/prompts.md](references/prompts.md) | 要生成素材时：提示词模板、尺寸表、三个翻车点 |
| [references/components.md](references/components.md) | 要写 CSS 时：九宫格数值、比例规则、验收清单 |
| `assets/plush-theme.css` | 直接复用或按项目改写 |
| `assets/img/` | 9 个成品毛绒件，可原样使用 |
| `assets/demo.html` | 组件样张，改类名时的参照 |
| `scripts/fur_asset.py` | 素材裁边、缩放、质心分析 |
| `scripts/subset_font.py` | 中文字体裁子集转 woff2 |
