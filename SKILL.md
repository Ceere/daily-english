---
name: daily-english
description: 制作并发布每日「可交互英文阅读页」——正文按句子成分切成小块标注主谓宾与从句、点词看音标释义并自动发音、译文与语法可展开、生词本与阅读打卡跨设备同步、往期可回顾。当用户要做每日英文短文、英语精读页、CET-4 阅读材料、生词本，或要把阅读页发布成固定链接、推送到企业微信时使用。
agent_created: true
---

# 每日英文阅读页

把一篇真实英文报道做成一个**可交互阅读页**：句子按成分切块、点词出释义并发音、生词可收藏、每期覆盖同一个链接。

产出三样东西：`lessons/<日期>.json`（课程数据）、`site/index.html`（页面）、以及覆盖发布后的固定分享链接。

## 这是自用实例

本仓库既是技能也是项目：`lessons/`、`history.md`、`cloud_config.json` 都在仓库根目录，**任何一台电脑 clone 下来直接在同一目录执行即可**，不要新建项目目录、不要新建应用、不要重建云表。

```
<仓库根>/                       工作目录，也是 --project
├── SKILL.md                    本文件，执行前先读
├── SPEC.md                     内容规范与格式的唯一依据
├── README.md                   固定链接、发布参数、生词总表
├── scripts/build_page.py       构建页面（含自检）
├── scripts/fix_audio.py        补语音
├── scripts/make_msg.py         生成企业微信消息
├── scripts/export_words.py     云端生词本 → README 生词总表 + 快照
├── assets/template.html        页面模板
├── lessons/YYYY-MM-DD.json     每期课程，全部历史；往期列表由此生成
├── history.md                  已发记录，幂等判断用
├── site/                       发布目录，始终同一个，链接才固定
├── archive/                    历史留档
├── cloud_config.json           云服务配置（已入库，生词本靠它）
└── words_snapshot.json         生词本离线快照
```

**为什么换电脑不用配置**：生词本在云端 `word_book` 表，页面里 `device_id` 固定为 `daily-english-reader-owner`，配置读 `cloud_config.json`，三者都随仓库走 → 同一本生词本；往期由 `lessons/` 扫描生成 → 同一份历史；发布固定到同一个 `appId` → 同一个链接。

## 每日流程

严格按顺序做：第 0 步拉代码，第 1 步查幂等。

### 0. 先拉取

```bash
git pull --rebase
```

SSH 已配好（`git@github.com:Ceere/daily-english.git`），仓库根就是工作目录。**每次动手前先拉**，避免与上一台机器的提交冲突。

### 1. 幂等检查（最重要）

读 `history.md`。**已有一行日期等于今天** → 今天这期早已发布，立刻结束，只回一句「今日已推送，跳过」，不要重新生成、不要重新发布、不要重复推送、也不要改 `history.md`。

只有今天没有记录时才继续。

### 2. 读规范与历史

读 `SPEC.md`（内容与格式的唯一依据）和 `history.md`（近 30 天用过的事件、文章要换掉）。

### 3. 选题与摘抄

- 主题固定为「经济 Economy」（用户 2026-12-13 指定，不再按星期轮换）。当天没合适的经济类素材时，先在同一主题内换事件或换来源，确实无稿才顺延相邻主题，并在 `history.md` 里标明实际主题。
- 联网找最近 1–2 天的一篇真实报道（Reuters / AP / BBC / CNBC / NPR / CBC / The Guardian 等）。
- 摘一段 **85–110 词**的**连续原文**（摘抄，不是改写），难度 CET-4，每 100 词 6–10 个生词。
- 自检五问：主体是谁 / 发生了什么 / 为什么 / 关键数据 / 影响。前四项齐备才发。
- 素材获取经验：`apnews.com` 正文常被 WebFetch 截断，可换转载站（today.com、independent.co.uk、cbc.ca/lite）取全文与发布时间；reuters.com 常 403。

### 4. 写课程 JSON

写到 `lessons/<今天日期>.json`，字段含义见 `SPEC.md` 第二节，结构参照 `lessons/` 里任意一期（最近一期即最新版式）。

最容易返工的是 `parse`（成分标注），规则见 `SPEC.md` 第三节，要点：

- 按顺序拼接所有 `t` 必须与 `en` **逐字相等**——空格、标点、引号原样留在片段里，空格跟在前一片段末尾。
- 一块是「一口气念得完的意群」（2–6 词）；引导词、并列名词、连词各自成块。
- 从句整块标 `c` 是错的：`c` 只装 `that/when/as/which` 这类引导词，从句内部拆 `cs/cv/co`（表语从句 `cp`）。
- `and/but/or/yet/nor` 一律单独成块标 `cc`，不要并进主语或谓语块。
- 直接引语里若有第二套主谓（如 `OCBC analysts said`），单独再标 `s`/`v`。

### 5. 构建并验收

```bash
python scripts/build_page.py lessons/<日期>.json
```

必须同时满足：

- 词数在 85–110（SPEC 允许 70–130，但每日固定用 85–110 更稳）；
- `语法标注 N/N 句` 为满额——不满额说明 parse 拼接与原文对不上，必须修到满额；
- 没有 `缺释义: ...`；
- 没有 `c 段太长` / `连词没单独成块` 的警告。

**缺释义**基本都是专名：`glosses` 里手工补（人名、地名、机构、复合词），有道对专名会返回「人名/地名」并被过滤成空。

语音若报 `失败 N`：

```bash
python scripts/fix_audio.py --date <日期>
python scripts/build_page.py lessons/<日期>.json   # 再 build 一次固化
```

### 6. 发布

先同步到本机固定发布目录（**不能直接发 `<仓库根>/site`**，否则平台会新建应用、换掉链接）：

```bash
python scripts/publish_sync.py
```

它会打印一行 `发布目录（…）: <路径>`。**只能发布这个路径**，`workbuddy_sites_deploy` 的参数固定，不得改动：

| 参数 | 值 |
|---|---|
| `appName` | `每日英文短文` |
| `domainPrefix` | `daily-english-reader` |
| `language` | `static` |
| `entryHtml` | `index.html` |
| `port` | `3000` |
| `startCmd` | `python3 -m http.server 3000 --bind 0.0.0.0`（沙箱里 `$PORT` 是空串，写死端口才起得来） |
| `userAskedToPublish` | `true` |

不要传 `appId`（平台按目录认应用，传了也没用）；发布成功返回的 `shareLink` 就是这台机器的固定链接，往后每期覆盖同一个，**绝不新建应用**。目录记录在仓库之外（`~/.workbuddy/english-daily-publish/publish_dir.txt`），所以换 clone 位置、换电脑都不会打乱本机的绑定。

如果返回的 `shareLink` 与预期的链接不一致，说明发布目录被换了：停下，把结果和实际路径报给用户，不要继续发第二次。

### 7. 推送企业微信（默认不做）

用户已明确不需要企业微信推送（2026-12-13 起），每日流程止于第 8 步。只有用户当天明确要求时才执行下面两步。

```bash
wecom-cli identity whoami          # 取授权真人 ID（wo 开头），只取 ID 本身
python scripts/make_msg.py --lesson lessons/<日期>.json \
    --link "<分享链接>" --chat-id "<授权人 ID>"
wecom-cli message aibot send --json "$(cat msg.json)"
```

消息版式由 `make_msg.py` 固定：标题行 → 今日短文标题 + 词数 + 来源 → 一句读法说明 → 分享链接 → 第一句原文 → 6–8 个生词的「词 中文」。

### 8. 收尾

- 往 `history.md` 追加一行：`| 日期 | 主题 | 来源 | 标题 |`；
- `cp lessons/<日期>.json archive/<日期>.json`、`cp site/index.html archive/<日期>.html`；
- `python scripts/export_words.py` —— 把云端生词本刷进 README 的生词总表与 `words_snapshot.json`（用户可能在页面上新收藏了词）。
- 入库并推到 GitHub：

```bash
git add lessons/<日期>.json history.md README.md words_snapshot.json scripts/ SKILL.md
git commit -m "lesson: <日期> <标题>"
git push
```

**推送失败时不要写 history**，留白才能让兜底任务重跑时认出「今天没发」。

## 失败处理

| 现象 | 处理 |
|---|---|
| `errcode 850003`（机器人消息权限过期） | 立即停止重试，如实说明需要重新授权，并把接口返回的授权链接**原样**给用户 |
| 某句语音反复 `NoAudioReceived` | 跑 `fix_audio.py` 换声线（Andrew→Ava→Brian→Guy），成功后重 build |
| 词数超区间 | 先挪起止点切出另一段连续原文；仍超就整句省枝节；最后才压缩改写并在 `source` 末尾标 `(adapted)` |
| 页面某句没有彩色标签 | 该句 parse 拼接与 `en` 对不上，按字符逐个比对空格与标点 |
| `export_words.py` 拉取失败 | 不影响发布，跳过即可；README 生词总表保持上次快照 |

## 改版式

只改 `assets/template.html`（CSS 变量在最上面，主题色、圆角、字号都在那里）。模板里四个占位符不能被删：`__LESSON__`、`__ARCHIVE__`、`__BUILD__`、`__PUBLIC_CONFIG__`。

## 已知坑

- `U.S.` 会被分词成 `u` + `s`；带重音字母的词（`El Niño`）会被拆成 `ni` + `o`，词典返回「镍／字母 O」这类噪音——选段时尽量避开。
- `Manhattan's`、`parade's` 这类所有格各算一个词，也要写 glosses。
- `lessons` 表只授 INSERT，同一天改了内容以页面内置数据为准，重新 build + 发布即可生效。
- 生词本写的是同一个 `device_id`，所以页面上的收藏不要清、`OWNER_ID` 不要改——改了等于换一本生词本，历史收藏就读不出来了。
