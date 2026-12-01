---
name: daily-english
description: 制作并发布每日「可交互英文阅读页」——正文按句子成分切成小块标注主谓宾与从句、点词看音标释义并自动发音、译文与语法可展开、生词本与阅读打卡跨设备同步、往期可回顾。当用户要做每日英文短文、英语精读页、CET-4 阅读材料、生词本，或要把阅读页发布成固定链接、推送到企业微信时使用。
agent_created: true
---

# 每日英文阅读页

把一篇真实英文报道做成一个**可交互阅读页**：句子按成分切块、点词出释义并发音、生词可收藏、每期覆盖同一个链接。适合每天一条、长期积累的英语精读。

产出三样东西：`lessons/<日期>.json`（课程数据）、`site/index.html`（页面）、以及发布后的固定分享链接。

## 目录约定

技能目录只放代码与模板；**项目目录**放内容与产物，两者分开，同一个技能可服务多个项目。

```
<skill>/                              技能本身（只读）
├── SKILL.md
├── SPEC.md                           内容规范与格式的唯一依据
├── scripts/build_page.py             构建页面
├── scripts/fix_audio.py              补语音
├── scripts/make_msg.py               生成企业微信消息
├── assets/template.html              页面模板（改样式改这里）
├── references/cloud-setup.md         云服务与生词本建表
└── examples/2026-12-01.json          完整样例，写 JSON 前先看它

<project>/                            项目目录（用户自建，--project 指向它）
├── lessons/YYYY-MM-DD.json
├── site/                             发布目录，始终同一个，链接才固定
├── history.md                        已发记录（幂等判断用）
├── archive/                          历史留档
├── cloud_config.json                 云服务配置（生词本用，不入库）
└── dict_cache.json                   词典缓存（自动生成）
```

## 首次准备（每个项目只做一次）

1. 建项目目录与子目录：`mkdir -p lessons site archive`，把 `history.md` 建好（表头两行即可）。
2. 开通云服务并建三张表，产出 `cloud_config.json` —— 见 `references/cloud-setup.md`。**生词本是云端的**，没有这一步，点收藏会提示「离线状态，收藏需要联网」，其余功能正常。
3. 发布一次：`workbuddy_sites_deploy`，目录指向 `<project>/site`，`language=static`，记下返回的分享链接——之后每天覆盖同一个 app，链接不变。

## 每日流程

严格按顺序做，第 0 步先做。

### 0. 幂等检查（最重要）

读 `history.md`。**已有一行日期等于今天** → 今天这期早已发布，立刻结束，只回一句「今日已推送，跳过」，不要重新生成、不要重复发布、不要重复推送、也不要改 `history.md`。

只有今天没有记录时才继续。

### 1. 读规范与历史

读 `SPEC.md`（内容与格式的唯一依据）和 `history.md`（近 30 天用过的事件、文章要换掉）。

### 2. 选题与摘抄

- 主题按星期轮换：周一/周四 经济；周二/周五 日常新闻；周三/周六 政治与政策；周日 科技与社会。当天没合适素材就顺延相邻主题。
- 联网找最近 1–2 天的一篇真实报道（Reuters / AP / BBC / CNBC / NPR / CBC / The Guardian 等）。
- 摘一段 **85–110 词**的**连续原文**（摘抄，不是改写），难度 CET-4，每 100 词 6–10 个生词。
- 自检五问：主体是谁 / 发生了什么 / 为什么 / 关键数据 / 影响。前四项齐备才发。
- 素材获取经验：`apnews.com` 正文常被 WebFetch 截断，可换转载站（today.com、independent.co.uk、cbc.ca/lite）取全文与发布时间；reuters.com 常 403。

### 3. 写课程 JSON

写到 `<project>/lessons/<今天日期>.json`，字段含义见 `SPEC.md` 第二节，先照 `examples/2026-12-01.json` 的结构抄。

最容易返工的是 `parse`（成分标注），规则见 `SPEC.md` 第三节，要点：

- 按顺序拼接所有 `t` 必须与 `en` **逐字相等**——空格、标点、引号原样留在片段里，空格跟在前一片段末尾。
- 一块是「一口气念得完的意群」（2–6 词）；引导词、并列名词、连词各自成块。
- 从句整块标 `c` 是错的：`c` 只装 `that/when/as/which` 这类引导词，从句内部拆 `cs/cv/co`（表语从句 `cp`）。
- `and/but/or/yet/nor` 一律单独成块标 `cc`，不要并进主语或谓语块。

### 4. 构建并验收

```bash
python scripts/build_page.py lessons/<日期>.json --project .
```

必须同时满足：

- 词数在 85–110（SPEC 允许 70–130，但每日固定用 85–110 更稳）；
- `语法标注 N/N 句` 为满额——不满额说明 parse 拼接与原文对不上，必须修到满额；
- 没有 `缺释义: ...`；
- 没有 `c 段太长` / `连词没单独成块` 的警告。

**缺释义**基本都是专名：`glosses` 里手工补（人名、地名、机构、复合词），有道对专名会返回「人名/地名」并被过滤成空。

语音若报 `失败 N`：

```bash
python scripts/fix_audio.py --date <日期> --project .
python scripts/build_page.py lessons/<日期>.json --project .   # 再 build 一次固化
```

### 5. 发布

用 `workbuddy_sites_deploy` 发布 `<project>/site`：

- `language=static`、`entryHtml=index.html`；
- `appId` 传该应用已有的 ID（第一次发布时记下来），**每天覆盖同一个应用，链接不变**；
- `appName`、`domainPrefix` 与首次保持一致；
- 用户明确要求每天更新到同一链接时才传 `userAskedToPublish: true`。

### 6. 推送企业微信（可选，用户要求时做）

```bash
wecom-cli identity whoami          # 取授权真人 ID（wo 开头），只取 ID 本身
python scripts/make_msg.py --lesson lessons/<日期>.json \
    --link "<分享链接>" --chat-id "<授权人 ID>" --project .
wecom-cli message aibot send --json "$(cat msg.json)"
```

消息版式由 `make_msg.py` 固定：标题行 → 今日短文标题 + 词数 + 来源 → 一句读法说明 → 分享链接 → 第一句原文 → 6–8 个生词的「词 中文」。

### 7. 收尾

- 往 `<project>/history.md` 追加一行：`| 日期 | 主题 | 来源 | 标题 |`；
- `cp lessons/<日期>.json archive/<日期>.json`、`cp site/index.html archive/<日期>.html`。

**推送失败时不要写 history**，留白才能让兜底任务重跑时认出「今天没发」。

## 失败处理

| 现象 | 处理 |
|---|---|
| `errcode 850003`（机器人消息权限过期） | 立即停止重试，如实说明需要重新授权，并把接口返回的授权链接**原样**给用户 |
| 某句语音反复 `NoAudioReceived` | 跑 `fix_audio.py` 换声线（Andrew→Ava→Brian→Guy），成功后重 build |
| 词数超区间 | 先挪起止点切出另一段连续原文；仍超就整句省枝节；最后才压缩改写并在 `source` 末尾标 `(adapted)` |
| 页面某句没有彩色标签 | 该句 parse 拼接与 `en` 对不上，按字符逐个比对空格与标点 |

## 改版式

只改 `assets/template.html`（CSS 变量在最上面，主题色、圆角、字号都在那里）。模板里四个占位符不能被删：`__LESSON__`、`__ARCHIVE__`、`__BUILD__`、`__PUBLIC_CONFIG__`。

## 已知坑

- `U.S.` 会被分词成 `u` + `s`；带重音字母的词（`El Niño`）会被拆成 `ni` + `o`，词典返回「镍／字母 O」这类噪音——选段时尽量避开。
- `Manhattan's`、`parade's` 这类所有格各算一个词，也要写 glosses。
- `lessons` 表只授 INSERT，同一天改了内容以页面内置数据为准，重新 build + 发布即可生效。
