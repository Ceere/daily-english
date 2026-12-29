# 每日英文阅读页（自用）

每天一期 CET-4 难度的真实英文报道，做成可交互阅读页：句子按主谓宾切块、点词看音标释义并自动发音、译文与语法可展开、生词可收藏、往期可回顾。

**固定链接（每期覆盖更新，链接不变）**：<https://daily-english-reader-43255.app.workbuddy.host/?sharecode=QUPLDDDU35>

这个仓库既是技能、也是项目本身：课程、脚本、历史、云配置、词典缓存全在里面。换台电脑 `git clone` 下来，`python scripts/build_all.py` 一条命令就能把全部往期页面原样重建——**生词在云端**（同一本），**往期在 `lessons/`**（同一个列表），**页面是 `lessons/` 的确定性产物**（同样的输入，任何机器输出同样的 HTML）。

唯一跟机器绑的是「发布」：平台按本地目录认应用，所以每台机器有且只有一个发布目录（记在 `~/.workbuddy/english-daily-publish/publish_dir.txt`），首次发布时建出这台机器的应用，之后永远复用它。

---

## 固定的发布目标

覆盖发布时这几个参数必须一致，否则会新建应用、换掉链接、丢掉往期和生词本的连续性。

| 参数 | 值 |
|---|---|
| `appName` | `每日英文短文` |
| `domainPrefix` | `daily-english-reader` |
| `language` / `entryHtml` | `static` / `index.html` |
| `port` / `startCmd` | `3000` / `python3 -m http.server 3000 --bind 0.0.0.0`（沙箱里 `$PORT` 是空串，必须写死 3000） |
| 发布目录 | 由 `python scripts/publish_sync.py --show` 打印，不要自己拼路径 |
| 分享链接 | 以 `workbuddy_sites_deploy` 返回的 `shareLink` 为准 |

**为什么发布目录不在仓库里**：平台按「本地目录」认应用。同一个目录反复发布 → 链接不变；换目录发布 → 新建应用、换链接（实测多出来的 `daily-english-reader-99122` 就是这么产生的，已下线）。所以每次发之前先同步：

```bash
python scripts/build_page.py lessons/<日期>.json   # 当天；全量重建用 build_all.py
python scripts/publish_sync.py                    # site/ → 本机固定发布目录，并打印路径
```

**只发布 `publish_sync.py` 打印出来的那个目录**，绝不要发 `<仓库>/site`。发布目录记录在仓库之外（`~/.workbuddy/english-daily-publish/publish_dir.txt`），所以删掉仓库重新 clone、或把仓库挪到别的路径，链接都不会变。

---

## 目录

```
daily-english/
├── SKILL.md                  每日流程（0–7 步）与失败处理，执行前先读
├── SPEC.md                   选题、摘抄、JSON 字段、成分标注的唯一依据
├── scripts/
│   ├── build_page.py         课程 JSON → site/index.html（含三项自检）
│   ├── build_all.py          按日期重建全部课程（换电脑复现用）
│   ├── fix_audio.py          语音失败时多声线重试
│   ├── publish_sync.py       site/ → 本机固定发布目录（链接不变的前提）
│   ├── make_msg.py           生成企业微信推送的 markdown
│   └── export_words.py       云端生词本 → README 生词总表 + 本地快照
├── assets/template.html      页面模板（样式、标签、点词、发音都在这）
├── lessons/                  每期课程 JSON，全部历史（往期列表从这里生成）
├── history.md                已发记录，幂等判断用
├── archive/                  历史页面留档（构建产物，不入库）
├── site/                     发布源（构建产物，不入库）
├── cloud_config.json         云服务配置，已入库
├── words_snapshot.json       生词本本地快照，由 export_words.py 生成
├── dict_cache.json           词典缓存，已入库（保证任何机器释义一致）
└── requirements.txt          运行时依赖（只有 edge-tts）
```

---

## 每天怎么跑

在仓库根目录，让 agent 读 `SKILL.md` 按步骤执行即可。要点只有一条：**先查 `history.md` 有没有今天**，有就跳过，避免重复生成和重复推送。

```bash
python scripts/build_page.py lessons/<日期>.json
python scripts/fix_audio.py --date <日期>          # 仅当上一步报语音失败
python scripts/build_page.py lessons/<日期>.json   # 再 build 一次固化音频
python scripts/export_words.py                     # 刷新生词总表与快照
```

构建的硬性验收：词数 **85–110**、`语法标注 N/N 句` 满额、无 `缺释义`、无 `c 段太长` 与 `连词没单独成块` 警告。

依赖：Python 3.9+、`pip install -r requirements.txt`（只有 `edge-tts`）、可联网（Edge TTS 合成语音、云数据库读写生词；释义走本地 `dict_cache.json`，不联网）。

新电脑第一次构建会为全部历史补齐语音（十分钟内），之后每期只合成当期新增的句子，通常一两秒。`site/audio/` 是音频缓存，别手动删；只在课程被删掉后才清理对应日期。

---

## 换一台电脑 / 验证能不能复现

```bash
git clone git@github.com:Ceere/daily-english.git && cd daily-english
pip install -r requirements.txt
python scripts/build_all.py
```

`build_all.py` 会把 `lessons/` 里每一期按日期顺序重建一遍，逐行打印词数、标注数，最后一行给出结论。判定复现成功的标准：

- 每行都是 `OK`，最后是 `共 14 期，通过 14，问题 0`；
- 页面里的版本号是**课程日期**而不是构建时刻（所以不同时间、不同机器构建的 HTML 完全一致）；
- 往期列表期数与 `lessons/` 文件数相同；
- 释义、音标全部命中 `dict_cache.json`，不会因为词典服务改版让同一课长出不同释义。

语音按「文本+音色+语速」哈希命名，缺的 mp3 会自动合成、文件名不变；万一时区/网络问题合成不了，页面会自动退回浏览器自带发音，阅读不受影响，下一次构建补上。

发布这台机器上的应用：`python scripts/publish_sync.py` 打印目录 → 用该目录发布，返回的 `shareLink` 就是这台机器的固定链接，之后每期都往它上面覆盖。

定时任务不随仓库走：新机器要在 WorkBuddy 里另建一个每天 8:00 的计划，让它读本仓库的 `SKILL.md` 按 0–8 步执行（先 `git pull --rebase`、查 `history.md` 幂等、构建验收、`publish_sync.py` + 发布、写 history/归档、`git push`）。

---

## 生词本

生词本存在云端 `word_book` 表，页面里身份固定为 `daily-english-reader-owner`（`assets/template.html` 的 `OWNER_ID`），配置来自 `cloud_config.json`：

| 项 | 值 |
|---|---|
| endpoint | `https://daily-english-reader-43255.app.workbuddy.host` |
| 身份（`device_id`） | `daily-english-reader-owner` |
| 表 | `word_book`（主键 `id`，唯一约束 `device_id + word`） |

因此**任何设备、任何浏览器打开同一个链接，收藏与取消收藏都作用在同一本生词本**。换电脑不需要迁移，也不需要重新收藏。

新电脑下载本仓库后，`words_snapshot.json` 是本地的一份离线副本（由 `scripts/export_words.py` 从云端拉取并覆盖），生词总表见文末。云端新增的生词不会自动进快照，跑一次 `export_words.py` 即可刷新。

---

## 历史记录

- `lessons/*.json`：每一期的完整数据。页面的「往期」列表由构建脚本扫描该目录生成，所以**把这些文件带到新电脑，往期就完整**。
- `history.md`：哪天发过什么，同时是幂等判断依据。
- `archive/<日期>.html`：当期页面快照，仅本地留档。

目前 `lessons/` 里存放全部历史（2026-11-22 起，共 14 期，最新 2026-12-05）。新增一期就往里加一个文件，往期列表自动变长，不需要额外维护索引。词数低于 85 或高于 110 的旧期（如 2026-11-30）是早期规范没收紧时写的，保持原样。

---

## 生词总表

<!-- WORDS:BEGIN -->

共 **147** 个词，按课程日期倒序。这一节由 `scripts/export_words.py` 自动生成，不需要手动维护。


**2026-12-27**（11 词）

| 词 | 音标 | 释义 |
|---|---|---|
| decade | /ˈdekeɪd/ | 十年（a decade ago 十年前） |
| exclusivity | /ˌekskluːˈsɪvəti/ | 独有性、专属感（指只有少数人才能拥有、象征尊贵的属性） |
| rarity | /ˈreərəti/ | 稀有、罕见（由 rare 派生） |
| gemstone | /ˈdʒemstəʊn/ | 宝石（经切割打磨、可用作首饰的矿物晶体） |
| erode | /ɪˈrəʊd/ | 侵蚀、削弱、逐渐破坏（erode the value 侵蚀价值） |
| scarcity | /ˈskeəsəti/ | 稀缺、稀少（指钻石长期靠「稀少」来支撑高价） |
| undermining | /ˌʌndəˈmaɪnɪŋ/ | 削弱、动摇（undermine 的现在分词 |
| quantities | /ˈkwɒntətiz/ | 数量、大量 |
| vast | /vɑːst/ | 巨大的、大量的（vast quantities 大量） |
| churning out | /ˈtʃɜːnɪŋ aʊt/ | 大量生产、成批造出（churn out 指快速、大批量地制造某种东西） |
| upending | /ʌpˈendɪŋ/ | 颠覆、彻底改变（upend 的现在分词 |

**2026-12-26**（2 词）

| 词 | 音标 | 释义 |
|---|---|---|
| long-term fiscal sustainability | /ˌlɒŋ ˈtɜːm ˈfɪskl səˌsteɪnəˈbɪləti/ | 长期财政可持续性 |
| cabinet | /ˈkæbɪnət/ | 内阁（首相领导的政府核心班子） |

**2026-12-23**（6 词）

| 词 | 音标 | 释义 |
|---|---|---|
| expect | /ɪkˈspekt/ | 预计、预期（retailers expect 零售商预计） |
| disposable | /dɪˈspəʊzəbl/ | 可自由支配的（disposable income 可支配收入） |
| decline | /dɪˈklaɪn/ | 下降、下滑 |
| volume | /ˈvɒljuːm/ | 总量、数量 |
| confederation | /kənˌfedəˈreɪʃn/ | 联合会、联盟 |
| linked to | /lɪŋkt tuː/ | 与……有关联、由……引起 |

**2026-12-22**（7 词）

| 词 | 音标 | 释义 |
|---|---|---|
| come into force | /kʌm ˈɪntuː fɔːs/ | 生效、开始实施 |
| commission | /kəˈmɪʃn/ | 委员会 |
| territories | /ˈterətriz/ | 领土、地区 |
| desperately | /ˈdespərətli/ | 极度地、迫切地 |
| blanket | /ˈblæŋkɪt/ | 全面的、一刀切的 |
| rivals | /ˈraɪvlz/ | 竞争对手 |
| brexit | /ˈbreksɪt/ | 英国脱欧 |

**2026-12-21**（6 词）

| 词 | 音标 | 释义 |
|---|---|---|
| appeals | /əˈpiːlz/ | 上诉 |
| inclined | /ɪnˈklaɪnd/ | 倾向于……的、愿意的 |
| act | /ækt/ | 法案、法令（此处在法律名称中 |
| imposed | /ɪmˈpəʊzd/ | 征收、强加 |
| refunds | /ˈriːfʌndz/ | 退款 |
| reimbursements | /ˌriːɪmˈbɜːsmənts/ | 退还、报销 |

**2026-12-17**（7 词）

| 词 | 音标 | 释义 |
|---|---|---|
| bids | /bɪdz/ | 力图、努力争取 |
| facility | /fəˈsɪləti/ | 便利工具、安排 |
| reuters | /ˈrɔɪtəz/ | 路透社 |
| rupiah | /ruːˈpiːə/ | 印尼盾（印度尼西亚货币单位） |
| undervalued | /ˌʌndəˈvæljuːd/ | 被低估的、币值偏低的 |
| hike | /haɪk/ | 加息、上调（利率） |
| consecutive month | /—/ | 连续第二个月 |

**2026-12-16**（11 词）

| 词 | 音标 | 释义 |
|---|---|---|
| combating | /ˈkɒmbætɪŋ/ | 打击、与……作斗争 |
| pledged | /pledʒd/ | 承诺、保证 |
| summit | /ˈsʌmɪt/ | 峰会（a G20 summit 二十国集团峰会 |
| sidelines | /ˈsaɪdlaɪnz/ | 场边、外围 |
| hit | /hɪt/ | 受到打击、遭受 |
| tariffs | /ˈtærɪf/ | （税收）关税（tariff 的复数） |
| sweeping | /ˈswiːpɪŋ/ | 大范围的、全面的（sweeping tariffs 大范围加征的关税） |
| diversify | /daɪˈvɜːsɪfaɪ/ | 使多样化、使多元化 |
| critical minerals | /—/ | 关键矿产 |
| ties | /taɪz/ | 关系、联系 |
| brazil | /brəˈzɪl/ | 巴西（南美洲最大经济体 |

**2026-12-13**（11 词）

| 词 | 音标 | 释义 |
|---|---|---|
| remarks | /rɪˈmɑːks/ | 评论，言论，话语 |
| tackling | /ˈtæklɪŋ/ | 应对、处理 |
| lawmakers | /—/ | 立法者，议员（lawmaker 的复数） |
| compliance | /kəmˈplaɪəns/ | 合规、遵守 |
| scrutiny | /ˈskruːtəni/ | 审查、严密注视 |
| amid | /əˈmɪd/ | 在……过程中，在……中 |
| smuggling | /ˈsmʌɡlɪŋ/ | 走私 |
| rent | /rent/ | 租金，租用费 |
| depreciating | /dɪˈpriːʃieɪtɪŋ/ | 正在贬值的 |
| saddling | /ˈsædlɪŋ/ | 使承担、把……压给 |
| recurring | /rɪˈkɜːrɪŋ/ | 反复发生的、经常性的 |

**2026-12-10**（4 词）

| 词 | 音标 | 释义 |
|---|---|---|
| citing | /ˈsaɪtɪŋ/ | 引用，引证（cite 的现在分词） |
| intensifying | /ɪnˈtensɪfaɪɪŋ/ | 加剧、变得更强 |
| quarter | /ˈkwɔːtə(r)/ | 四分之一 |
| structurally | /ˈstrʌktʃərəli/ | 结构性地（指不是一时波动，而是经济结构层面长期存在的状态） |

**2026-12-06**（6 词）

| 词 | 音标 | 释义 |
|---|---|---|
| headquarters | /ˌhedˈkwɔːtəz; ˈhedˌkwɔːtəz/ | 总部，总公司 |
| placards | /ˈplækɑːdz/ | 标语牌（placard 的复数，游行时手举的硬纸板或木牌） |
| regulation | /ˌreɡjuˈleɪʃn/ | 规章制度，规则 |
| rebellion | /rɪˈbeljən/ | 叛乱、反抗（Extinction Rebellion 组织名的后半） |
| demonstration | /ˌdemənˈstreɪʃn/ | 示威游行 |
| protesters | /prəˈtestəz/ | 抗议者、示威者 |

**2026-12-02**（7 词）

| 词 | 音标 | 释义 |
|---|---|---|
| drones | /drəʊnz/ | 无人机，遥控飞机，无人驾驶飞行器（drone 的复数形式） |
| reconnaissance | /rɪˈkɒnɪsns/ | 侦察 |
| military | /ˈmɪlətri/ | 军事的，军队的 |
| ukraine | /juːˈkreɪn/ | 乌克兰 |
| arson | /ˈɑːsn/ | 纵火 |
| intelligence | /ɪnˈtelɪdʒəns/ | 情报、情报机构 |
| sabotage | /ˈsæbətɑːʒ/ | 蓄意破坏、 sabotage |

**2026-12-01**（8 词）

| 词 | 音标 | 释义 |
|---|---|---|
| auto | /ˈɔːtəʊ/ | 汽车的 |
| tires | /ˈtaɪəz/ | 轮胎 |
| mild | /maɪld/ | （天气）温和的、偏暖的 |
| dating back to | /—/ | 追溯至、最早可追到 |
| meteorologist | /ˌmiːtiəˈrɒlədʒɪst/ | 气象学家 |
| millimetres | /ˈmɪlɪmiːtəz/ | 毫米 |
| as of | /—/ | 截至、到……为止 |
| ottawa | /ˈɒtəwə/ | 渥太华 |

**2026-11-30**（8 词）

| 词 | 音标 | 释义 |
|---|---|---|
| account for | /—/ | 占（比例） |
| figures | /ˈfɪɡəz/ | （figure 的复数）数字，统计数字 |
| frustration | /frʌˈstreɪʃn/ | 不满、沮丧 |
| exceeded | /ɪkˈsiːdɪd/ | 超过、超出 |
| e-commerce | /ˈiː kɒmɜːs/ | 电子商务 |
| analytics | /ˌænəˈlɪtɪks/ | 数据分析 |
| preliminary | /prɪˈlɪmɪnəri/ | 初步的、初步统计的 |
| brick-and-mortar | /ˌbrɪk ən ˈmɔːtə/ | 实体的、有店面的 |

**2026-11-29**（7 词）

| 词 | 音标 | 释义 |
|---|---|---|
| separate | /ˈsepəreɪt/ | 分开、拆开 |
| sideline | /ˈsaɪdlaɪn/ | 把……排除在外、弃用（原意「边线」，动词义是让某人某物靠边站） |
| school-issued | /skuːl ˈɪʃuːd/ | 学校配发的（名词 + 过去分词构成的复合形容词 |
| districts | /ˈdɪstrɪkts/ | 学区（district 的复数） |
| giant | /ˈdʒaɪənt/ | 巨头（the tech giant 科技巨头，媒体常用说法） |
| pitting | /ˈpɪtɪŋ/ | 使……对立、使相斗 |
| permanent | /ˈpɜːmənənt/ | 永久的、长期的 |

**2026-11-28**（17 词）

| 词 | 音标 | 释义 |
|---|---|---|
| neutrality | /njuːˈtræləti/ | 中立 |
| demonstrate | /ˈdemənstreɪt/ | 表明、体现（此处不是「示威游行」） |
| multiculturalism | /ˌmʌltiˈkʌltʃərəlɪzəm/ | 多元文化主义（主张不同族裔共存、各自保留文化与宗教） |
| embraced | /ɪmˈbreɪst/ | 欣然接受、奉行 |
| crosses | /ˈkrɒsɪz/ | 十字架（cross 的复数，基督教的标志） |
| christian | /ˈkrɪstʃən/ | 基督教的（Christian crosses 基督教十字架） |
| jewish | /ˈdʒuːɪʃ/ | 犹太人的、犹太教的（Jewish skullcaps 犹太小圆帽） |
| skullcaps | /ˈskʌlkæps/ | 小圆帽（犹太男性祈祷时戴的浅圆帽，skullcap 的复数） |
| turbans | /ˈtɜːbənz/ | 缠头巾（锡克教男性缠在头上的布巾，turban 的复数） |
| headscarves | /ˈhedskɑːvz/ | 头巾（穆斯林女性遮住头发与颈部，headscarf 的复数） |
| constitutional | /ˌkɒnstɪˈtjuːʃənl/ | 宪法的 |
| certain | /ˈsɜːt(ə)n/ | 必然的，必定的 |
| affirmed | /əˈfɜːmd/ | 确认、认定（affirm 的过去式 |
| religious | /rɪˈlɪdʒəs/ | 宗教的（religious symbols 宗教标志） |
| in positions of authority | /—/ | 担任有权力的职位 |
| quebec | /kəˈbek/ | 魁北克（加拿大东部法语省份，世俗法争议的中心） |
| upheld | /ʌpˈheld/ | 维持（原判）、裁定有效 |

**2026-11-27**（16 词）

| 词 | 音标 | 释义 |
|---|---|---|
| abundance | /əˈbʌndəns/ | 大量、丰富 |
| jersey | /ˈdʒɜːzi/ | 新泽西州 |
| coasts | /kəʊsts/ | （海洋）海岸 |
| flooding | /ˈflʌdɪŋ/ | 洪水泛滥 |
| skyscrapers | /ˈskaɪskreɪpəz/ | 摩天大楼，摩天大厦（skyscraper 的复数形式） |
| canyons | /ˈkænjənz/ | （地理）峡谷（canyon 的复数） |
| wind-swept | /ˈwɪndswept/ | 被风扫过的、迎风的 |
| balloons | /bəˈluːn/ | 气球 |
| massive | /ˈmæsɪv/ | 巨大的、笨重的 |
| strengthening | /ˈstreŋθnɪŋ/ | 加强，增强，加固（的过程或行为） |
| in an abundance of caution | /—/ | 出于万分谨慎 |
| postponed | /pəˈspəʊnd/ | 延期，缓办（postpone 的过去式和过去分词） |
| parade | /pəˈreɪd/ | 游行 |
| iconic | /aɪˈkɒnɪk/ | 标志性的、深入人心的（指一个事物成了某地或某时代的象征，如梅西游行之于纽约） |
| disrupted | /dɪsˈrʌptɪd/ | 打乱、中断 |
| foul | /faʊl/ | 恶劣的、糟糕的 |

**2026-11-26**（2 词）

| 词 | 音标 | 释义 |
|---|---|---|
| appetizers | /ˈæpɪtaɪzəz/ | 餐前开胃小吃 |
| turkey | /ˈtɜːki/ | 火鸡 |

**2026-11-25**（4 词）

| 词 | 音标 | 释义 |
|---|---|---|
| massachusetts | /ˌmæsəˈtʃuːsɪts/ | 马萨诸塞州（美国东北部州，首府波士顿 |
| arizona | /ˌærɪˈzəʊnə/ | 亚利桑那州（美国西南部州，与墨西哥接壤） |
| evict | /ɪˈvɪkt/ | 驱逐、赶出 |
| eligible | /ˈelɪdʒəbl/ | 符合条件、有资格的（be eligible for sth 有资格领取某物） |

**2026-11-24**（6 词）

| 词 | 音标 | 释义 |
|---|---|---|
| tournaments | /ˈtɜːrnəmənt/ | 锦标赛，联赛 |
| jamaica | /dʒəˈmeɪkə/ | 牙买加（加勒比海岛国，首次承办国际足联世界大赛） |
| rica | /ˈriːkə/ | 里卡 |
| costa | /ˈkɒstə/ | 科斯塔 |
| regional | /ˈriːdʒənl/ | 区域的、地区性的 |
| ratified | /ˈrætɪfaɪd/ | 正式批准、核准（ratify 的过去分词 |

**2026-11-22**（1 词）

| 词 | 音标 | 释义 |
|---|---|---|
| accelerated | /əkˈseləreɪtɪd/ | 加速的，加快的 |

<!-- WORDS:END -->

---

## 备注

- `cloud_config.json` 里的 `publishableKey` 本来就会写进公开页面，`OWNER_ID` 也是固定常量。两者合起来等于「谁拿到都能往这本生词本里写」，所以**这个仓库保持私有**，分享链接也只自己用。
- 页面内置的是当期数据，云端 `lessons` 表只作历史快照备份；改内容后重新 build + 覆盖发布即可生效。
- 企业微信推送失败（`errcode 850003`）说明机器人消息权限过期，需要重新授权，不影响页面正常发布。
