# 每日英文阅读页 · Daily English Reader

一个 WorkBuddy 技能：把每天一篇真实英文报道，做成**可交互的英文精读页**。

不是「阅读器 + 查词」，而是把句子拆开讲：正文按句子成分切成小块标出主谓宾与从句，点任意词立刻出音标、中文释义并自动发音，每句可展开译文与语法，生词收藏跨设备同步，每天覆盖同一个链接。

- 线上示例：发布后你会得到一个固定链接，形如 `https://<你的域名>/?sharecode=<码>`（每期覆盖同一个链接，不新建应用）

## 它长什么样

| 能力 | 说明 |
|---|---|
| 成分切块 | 主/谓/宾/表/状/从句按「一口气念得完的意群」切块，一块一块背；从句内部再标从主/从谓/从宾 |
| 点词即查 | 音标 + 中文释义 + 自动发音，可切美音/英音；复合词、专名、财经语境词手工写释义 |
| 整句朗读 | 每句有预生成的 MP3（Edge 神经语音），也可听英音，失败自动退回系统语音 |
| 译文与语法 | 每句可展开：中文翻译 + 讲主干、从句作用、非谓语功能、时态语态的解析 |
| 生词本 | 收藏的词存在云端，换设备也在；配套阅读打卡与连续天数 |
| 往期回顾 | 近 40 期可回翻，标注与当期同版式 |
| 一键推送 | 可选：把当日摘要推送到企业微信 |

## 安装

技能目录放进 WorkBuddy 的 skills 目录：

```bash
git clone git@github.com:Ceere/daily-english.git
cp -r daily-english ~/.workbuddy/skills/daily-english     # macOS / Linux
# Windows: 复制到 C:\Users\<你>\.workbuddy\skills\daily-english
```

此后在会话里说「做今天这期每日英文」即会命中该技能。

## 快速开始

```bash
# 1. 建项目目录（放内容与产物，和技能目录分开）
mkdir -p ~/my-english/lessons ~/my-english/archive && cd ~/my-english

# 2. 拿一期样例先跑通
cp ~/.workbuddy/skills/daily-english/examples/2026-12-01.json lessons/
python ~/.workbuddy/skills/daily-english/scripts/build_page.py lessons/2026-12-01.json --project .
# → 句子 5 句 / 正文 99 词 / 语法标注 5/5 句

# 3. 看效果
open site/index.html 2>/dev/null || start site/index.html
```

发布与生词本：

1. 用 `workbuddy_sites_deploy` 发布 `site/`（`language=static`），得到固定分享链接；
2. 生词本需要云服务，见 [`references/cloud-setup.md`](references/cloud-setup.md) —— 建三张表 + RLS 策略，产出 `cloud_config.json`。

之后每天只需写一个 `lessons/<日期>.json`，跑一次构建，覆盖发布。

## 依赖

- Python 3.9+
- `edge-tts`（生成朗读音频；不装则页面退回浏览器语音合成）
- 联网（有道词典查词，结果缓存在 `dict_cache.json`）

```bash
pip install edge-tts
```

## 仓库结构

```
SKILL.md                    技能主文档（工作流、验收标准、已知坑）
SPEC.md                     内容规范：选题、摘抄、JSON 字段、成分标注细则
scripts/build_page.py       课程 JSON → site/index.html
scripts/fix_audio.py        补齐失败的语音（多声线重试）
scripts/make_msg.py         生成企业微信 markdown 消息
assets/template.html        页面模板（CSS 变量在最上面，改样式改这里）
references/cloud-setup.md   云服务、三张表、RLS 策略
examples/2026-12-01.json    完整课程样例
```

## 写一期内容要注意的

生词密度每 100 词 6–10 个，难度按 CET-4；摘要必须是**连续原文**，不是改写。构建时脚本会自检三件事：词数与句数、`parse` 拼接是否与原文逐字相等、`c` 段是否只装了引导词——任何一条不通过都不要发布。

细则见 [`SPEC.md`](SPEC.md) 与 [`SKILL.md`](SKILL.md)。
