# 每日英文短文 · 内容规范（Daily English Reading）

读者：CET-4 水平的中国学习者，用一年每日短篇循序渐进提升阅读。

成品：一个**可交互阅读页**——正文按句子成分切成短块，每个成分下面一条独立虚线，一块一块背；生词只加粗；点任意词或短语，底部弹出音标与中文释义并自动发音；句中用彩色小标签标出主谓宾与从句，从句内部用虚线小标签标出从主/从谓/从宾；每段可展开译文与语法解析；生词本跨设备同步。每天早上覆盖更新同一个链接。

## 一、每日流程

1. **选题与摘抄**：按星期轮换主题，在最近 1–2 天的真实英文报道里，取一段**连续原文**，让只读这一段的人能讲清这条新闻（验收标准见第四节）。
2. **写课程 JSON**：`lessons/YYYY-MM-DD.json`，结构见第二节。
3. **构建并验收**：`python build_page.py lessons/YYYY-MM-DD.json`，生成 `site/index.html`，自动查词典并缓存到 `dict_cache.json`。构建输出需满足：词数在区间内、语法标注与句数相等、无缺释义、无警告。再当新闻通读一遍，确认只读这一段就能讲清发生了什么。
4. **发布并归档**：把 `site` 目录发布成同一个应用（链接固定，内容覆盖更新）；发布成功后把记录追加到 `history.md`，并把 `lessons/<日期>.json` 与 `site/index.html` 复制到 `archive/`。

## 二、课程 JSON

```json
{
  "title": "中文标题（一句话点明这篇讲什么）",
  "date": "YYYY-MM-DD",
  "topic": "经济 Economy",
  "source": "Reuters · YYYY-MM-DD",
  "keywords": ["正文中真实出现的表面形式"],
  "phrases": [
    {"t": "正文中真实出现的搭配", "phone": "", "senses": ["中文释义 + 用法说明"]}
  ],
  "glosses": { "需要人工释义的词": {"phone": "音标", "senses": ["词性. 中文释义"], "lemma": ""} },
  "sentences": [
    {
      "en": "英文原句",
      "zh": "对应中文翻译",
      "grammar": "语法解析 HTML",
      "parse": [{"t": "The dollar ", "r": "s", "g": 0}]
    }
  ]
}
```

- **句子切分**：3–6 句，一句一段，译文逐句对应。
- **keywords**：6–8 个，写正文中真实出现的**表面形式**（`reinforced` 而非 `reinforce`），页面按此加粗。生词只加粗、不划线。
- **phrases**：0–5 条，从正文原样摘的搭配（`in line with`、`for the first time`），`t` 与正文逐字一致（匹配时按小写、整词边界），点一下给整条释义并朗读。`senses` 手工写；`phone` 可留空，构建时自动把组成词的音标依次拼接成短语音标并生成整条短语音频。短语之间彼此独立、同一句内。
- **glosses**：以下三类手工写——
  1. 复合词（`safe-haven`、`basis-point`）；
  2. 财经/政治语境有特定含义的词（`yield` 写「收益率」、`hike` 写「加息」）；
  3. 机构简称与专名（`Adobe`、`SpendingPulse`、`Iran`）。
  词典缺音标的连字符复合词与所有格，构建时自动按部件 / 词尾补全音标。
- **grammar**：每句都给，讲清主干（主谓宾）、从句类型与作用、非谓语（分词/不定式/动名词）的功能、时态语态的选择理由。用 `<b>` 标术语、`<br>` 换行，中文讲解，术语保留英文。

## 三、成分标注 parse

把整句按句子成分切成连续片段，页面据此标出主谓宾与从句。

**顶层 `r` 取值**

| 值 | 成分 | 值 | 成分 |
|---|---|---|---|
| `s` | 主语 | `c` | 从句引导词（that/when/as/which 等） |
| `v` | 谓语 | `cc` | 连词 |
| `o` | 宾语 | `cs` | 从句主语 |
| `p` | 表语 | `cv` | 从句谓语 |
| `m` | 状语 | `co` | 从句宾语 |
|  |  | `cp` | 从句表语 |

**连词单独成块**：`and` / `but` / `or` / `yet` / `nor` 以及句首的 `But` / `And` 各占一块，标 `cc`；主语块从连词之后的名词开始。页面读作 `连but 主they 谓saw 宾fewer visitors`。从句内部、并列谓语、并列宾语里的连词同样标 `cc`：`从谓was up … 连and 从谓was up`；`宾gasoline 连and 宾some consumer goods`；`both … and`、`not only … but also` 里的连词同此。逗号留在前一块末尾，连词块自带尾随空格：

```json
{"t": "stores, ", "r": "o", "g": 3}
{"t": "but ", "r": "cc", "g": 4}
{"t": "they ", "r": "s", "g": 5}
```

**从句内部再分一层**：任何从句都拆成 `cs` / `cv` / `co`（表语从句用 `cp`），`c` 只装引导词本身（`that `、`if `、`when `、`which `）。that 定语从句、if/when/because 状语从句、省略 that 的宾语从句、分词短语里嵌的从句，一律照此拆；引导词省略时直接从 `cs` 开始。从句内部再往下只拆一层，从句里的状语仍用 `m`。

**切块细度**：一块是「一口气念得完的意群」，通常 2–6 个字词。引导词单独成块（`with `、`about `、`after `）；并列的名词或形容词逐项成块（`strong winds,` / `heavy rain` / `and flooding`）；独立主格与复合宾语按「引导词 / 名词 / 分词」三块走（`with ` / `air travel ` / `disrupted,`）；分词、不定式带宾语时与宾语分开（`from wearing ` + `religious symbols`）。示例（`Foul weather …` 一句切 13 块）：

```
Foul weather / has disrupted / Thanksgiving Day / for much of the U.S., /
with / air travel / disrupted, / warnings / issued / for those on the roads, /
and / the iconic Macy's parade / postponed.
```

**分组 `g`**：同一成分内部的细分片段共用一个 `g`（组号从 0 递增），页面只在组首标一次成分标签，组内片段之间画浅灰斜线 `/`：

```json
{"t": "with ", "r": "m", "g": 4}
{"t": "air travel ", "r": "m", "g": 4}
{"t": "disrupted, ", "r": "m", "g": 4}
```

相邻但语义上是两个独立状语的（`for…` / `with…` / `warnings…`），各给一个 `g`。没有 `g` 的课程按「一块即一组」渲染。

**拼接一致**：每个片段原样切自 `en`，按顺序直接拼接与 `en` 逐字相等，空格、标点、引号都留在片段里。空格跟着前一块走（`"The dollar "`、`"held "`），只有 `en` 末尾那段没有尾随空格。

**构建校验**：`build_page.py` 检查三件事并打印结果——拼接是否与 `en` 逐字相等、`c` 段是否在 3 个词以内、连词是否单独成块标了 `cc`。三项全部通过、输出无警告即视为合格；拼接不一致的句子，页面会退回无标签版本。

**标注写法（汇报与讲解统一用）**：一个成分只在组首标一次，组内片段用 ` / ` 分隔：

```
主Foul weather 谓has disrupted 宾Thanksgiving Day 状for / much of the U.S.,
状with / air travel / disrupted, 状warnings / issued / for those on the roads,
连and 状the iconic Macy's parade / postponed.
```

从句写作 `从that 从主it 从谓was postponing 从宾the event`，`从` 后接从主/从谓/从宾/从表，跨组不沿用；连词单写成 `连and` / `连but`。JSON 里每个片段单独记 `r`，两种写法信息等价。

**细分标签 `lbl`（可选，推荐）**：块首可加 `"lbl": "伴随/结果状语"` 这类具体名称，页面直接用它在块首上标替代默认的「主/谓/状/从」小字；组内后续片段仍不重复标。用于把状语说清楚（时间/地点/方式/程度/伴随/结果/比较/来源状语等）、把从句说明白（宾语从句/定语从句/时间状语从句等），以及给分词后置定语、不定式宾补（`后置定语`、`宾补`）命名。`r` 仍按上表填，`lbl` 只改显示文字，不影响拼接校验。

**词义修正**：词典对变形词按常见度排序，`rose` 第一条是「玫瑰」、`fell` 第一条是「山冈/砍伐」、`said` 第一条是法条形容词——脚本已自动把「原形+过去式/过去分词/复数…」那条提前并按句子成分（谓语位优先 `v.`）重排，`SENSE_OVERRIDES` 钉死了最易误读的一批；仍与语境不符的词（如 `measures` 作动词、`gain` 作名词、`pushing` 作分词）在 `glosses` 里写语境释义覆盖。

## 四、选题与摘抄

**完整性是第一验收项。** 读者只读这一段，要能自己讲出这条新闻。摘完做新闻五问自检：

1. **主体是谁**——哪国消费者、哪家公司、哪个机构、哪个人；
2. **发生了什么**——能用一句中文概括这件事本身；
3. **为什么 / 背景**——通胀、战事、政策、天气等推动它的原因；
4. **结果或关键数据**；
5. **影响或下一步**（可缺，前四项齐备即可发布）。

- **主体在场**：主体名词第一次出现的那一句放进段内，段落从有名字的地方开始。
- **末句收得住**：最后一句落在一个完整的判断或事实上，段落读起来有头有尾。
- **取段方式**：在句子边界上取连续一段，起止落在句号、分号或段落的自然停顿处，中间每一句都保留。结论句、评价句（`did not account for…`、`that explains why…`）与它依赖的数据句放在同一段内。
- **指代在段内**：`this` / `that` / `it` / `they` / `the figure` / `all the growth` 这类回指，指的对象出现在同一段里。
- **词数**：常规 70–130 词；完整叙事需要时放到 150 词。`build_page.py` 会打印实际词数。
- **原文优先**：能整段原文就用原文，保留原有因果链与限定语（`preliminary`、`according to…`、`did not account for all…`），因为限定语本身就是意思的一部分。
- **长度处理顺序**：① 挪起始点或结束点，切出一段能自圆的连续原文；② 保留主干、整句省去与主旨无关的枝节句（旁证机构的另一个数字、人物引语、产品清单）；③ 仍超 150 词时压缩改写，保留事实、数字、因果与限定语，句子可合并，不引入原文没有的信息，并在 `source` 末尾标 `(adapted)`，如 `"AP · 2026-11-28 (adapted)"`。
- **生词密度**：每 100 词 6–10 个生词，其余在 CET-4 已学范围内。
- **题材选择**：优先叙事清楚、单一事件的报道；遇到法律条文、量化细节、长串数字、三层以上从句嵌套、需要背景知识才懂的梗时，换一篇。
- **主题固定**：全部为「经济 Economy」（2026-12-13 用户指定，不再按星期轮换）。当天没有合适的经济类素材时，先在同一主题内换事件、换来源，确实无稿才顺延相邻主题，并在 `history.md` 的主题列标明实际主题。
- **去重**：先读 `history.md`，30 天内用过的同一事件、同一篇文章换掉。
- **来源优先**：Reuters / AP / BBC / CNBC / NPR / The Guardian / Al Jazeera。

## 五、环境与路径

- 工作目录：仓库根（`git clone` 下来的那个目录，命令都在这里执行，不要另建项目目录）
- `build_page.py` 构建脚本；`build_all.py` 全量重建；`template.html` 页面模板（改样式改这里）
- `lessons/` 每日课程 JSON；`site/` 构建产物，发布前由 `publish_sync.py` 同步到本机固定发布目录
- `dict_cache.json` 词典缓存，已入库，保证任何机器释义一致
- `site/audio/<日期>/` 每日语音 MP3，构建时生成，文件名按内容哈希；有课的日子永久保留
- `history.md` 已发记录；`archive/` 历史留档
- 应用名：每日英文短文；每期覆盖同一个链接（发布目录见 `publish_sync.py --show`）

## 六、云服务

应用已开通云服务，与发布链接同一应用。

- 客户端 SDK 用 CDN 形式 `@tencent-ai/workbuddy-cloud-sdk@dev`，初始化参数取自 `cloud_config.json`（`build_page.py` 注入页面的 `PUBLIC_CONFIG`）。
- 数据表（public schema，均开 RLS）：

  | 表 | 用途 | 权限 |
  |---|---|---|
  | `lessons` | 每期课程存档（payload JSONB，含 words 释义） | anon 可 SELECT / INSERT（payload ≤ 300KB） |
  | `word_book` | 生词收藏（device_id + word 唯一） | anon 可 SELECT / INSERT / DELETE，按 device_id 长度门槛 |
  | `reading_days` | 阅读打卡（device_id + lesson_date 唯一） | anon 可 SELECT / INSERT |

- 页面行为：加载时先取 `lessons` 最新一期（比内置数据新则覆盖显示）→ 把当前一期写入 `lessons`（重复忽略）→ 读 `word_book` → 读近 40 期生成「往期回顾」→ 写当日打卡并算连续天数。任一云调用失败时静默降级，页面照常可读。
- 往期读取顺序：本地归档 → 云端。`build_page.py` 每次构建把 `lessons/*.json` 全部导出成 `site/archive/<日期>.json`（与当前版式同版本）；页面切往期时先 `fetch("archive/<日期>.json")`，失败再退回云端 `lessons.payload`。云端 `lessons` 表只接受 INSERT，历史行可能停在旧版式，本地归档保证往期的从句标注完整。
- 「往期回顾」列表 = 本地 `ARCHIVE`（构建时注入模板的 `__ARCHIVE__`）∪ 云端 `lessons` 日期，按日期倒序去重；云端读不到也能正常翻往期。
- 当天内容固定用内置数据（`HOME = DATA_BAKED`），点「回今天」直接 `render(HOME)` 重建；页面按 `remote.date > DATA_BAKED.date` 判断是否采用云端，同一天以内置内容为准。
- `word_book` / `reading_days` 的写入用 `ignoreDuplicates: true`（DO NOTHING）；`lessons` 表未授予 UPDATE 权限，写入用 INSERT。
- 身份用固定共享常量 `OWNER_ID = "daily-english-reader-owner"`（写在模板里），所有设备读写同一份 `word_book` / `reading_days`，生词本与连续天数跨设备一致，无需登录。RLS 只校验 `length(device_id) >= 8`。
- 旧数据迁移：模板里的 `migrateLegacy()` 首次打开把旧版按设备 UUID 存的记录搬到 `OWNER_ID` 名下，只执行一次（localStorage 标记 `de_book_migrated`）。
- 这是单用户应用的做法，全体共用一份生词本；将来要多人各用各的，接 `cloud.auth` 换成真实 owner 身份。
- 定时任务无需写库：每期发布后，页面首次打开会自行把这一期存档进 `lessons`。

## 七、发音

朗读走「优先音频文件 + 系统语音兜底」，模板已内置，日常更新课程不用改代码。

- **整句与短语**：构建时用 `edge-tts`（微软 Edge 神经语音，免费无需密钥）把每句、每条短语合成到 `site/audio/<日期>/<sha1>.mp3`，文件名按内容哈希，重复构建自动复用。美音 `en-US-AndrewMultilingualNeural`（语速 `-6%`），英音 `en-GB-SoniaNeural`。产物是静态文件，随 `site/` 发布，页面点击才加载，首句与短语提前预取。`KEEP_AUDIO_DAYS = 14`。合成失败时该处不写 `audio` 字段，页面自动用系统语音。
- **单词**：有道真人音频 `https://dict.youdao.com/dictvoice?audio=<词>&type=2`（`type=1` 英音 / `type=2` 美音）。复合词把 `-` 和 `/` 换成空格再请求（`safe haven` 可正常返回）。
- **降级链**：MP3 加载失败或 `play()` 被拒 → 有道音频 → `speechSynthesis`（`en-US` / `en-GB`）。
- **交互**：点正文任意词弹出卡片并自动读美音，卡片内可切「美音 / 英音」重播；关闭卡片停止播放。每段工具栏的「朗读」按钮播该句 MP3，再点变「停止」。
- **预取**：渲染后对 6–8 个生词预加载有道音频，对首句与短语预加载 MP3（idle 时），点开即出声。
- 换语音供应商时改 `build_page.py` 的 `synth_mp3()` 与两个 `VOICE` 常量即可（DeepSeek 只有 `chat/completions`，没有语音合成接口）。

## 八、常见情况的处理

- **专名释义**：人名、地名、机构缩写出现时，在 `glosses` 里手工写释义；有道对专名返回「人名/地名」条目，`build_page.py` 会过滤成空并报「缺释义」。
- **词典取空**：页面显示「没有查到释义」，属正常降级，重跑一次构建会重新请求。
- **复合词发音**：按上文把 `-` / `/` 换成空格再请求有道。
- **同一天要改内容**：`lessons` 表只接受 INSERT，同一天旧 payload 保留原样；页面以内置内容为准，改完重新构建发布即生效。
- **往期标注缺失**：往期一律先读本地 `archive/<日期>.json`，那里是与当前版式同版本的导出。
- **词数超区间**：先挪起止点，仍超就整句省枝节，最后才压缩改写并标 `(adapted)`。
