# Persian (fa) glossary

Draft for owner review (2026-10-12). One Persian term per concept; every `book/fa/` chapter uses these. Rows marked **⚠** are choices I am unsure of and want a decision on before the rest of the book is translated. The count column is how often the Chinese term appears in the bodies of `book/*.md` (sources and cost tags excluded), so the list covers what actually recurs.

## Conventions applied in every chapter

| Topic | Rule |
|---|---|
| Field labels | `- هزینه:` · `- به زبان ساده:` · `- فایده:` · `- سطح شواهد: A/B/C` · `- منابع:` · `- توضیحات:` (ASCII colon, text on the same line; SSOT `translate/rules/fa.json`) |
| Dispute marker | Notes start with `محل اختلاف:` (争议). The site parser needs this word added to its regex in the full-language PR |
| TODO marker | Keep the literal `TODO` and add `نیاز به بررسی`: `(TODO: نیاز به بررسی)`; the site's TODO badge matches the Latin word |
| Status line | `> ترجمهٔ غیررسمیِ [book/NN-….md](../NN-….md). در صورت هرگونه اختلاف، متن اصلی چینی معتبر است.` (link form, so the CJK gate skips it) |
| Back-link | `[← بازگشت به فهرست اصلی](../../README.fa.md)` |
| Translator's note | `> یادداشت مترجم: …` directly under the H1; the only place for localisation (Iranian numbers, currency) |
| File names | ASCII slugs mirrored from `book/en/` (`book/fa/06-The-Anti-List.md`), same reason as Arabic: RTL file names break tooling |
| Digits | Western digits 0–9 everywhere, `.` decimal, `,` thousands (`14,641`, `0.91–1.10`). Never ۰–۹ or Arabic-Indic digits. 万/亿 are folded into full digits (`1.4 万` → `14,000`) |
| Dates | Day, Persian month name, year in digits (`4 ژوئن 2026`); Gregorian, not Solar Hijri |
| Punctuation | « » for quotes (replaces 「」 and “ ”), `،` comma, `؛` semicolon, `؟` question mark, no `!` |
| Half-space (ZWNJ) | `می‌`/`نمی‌` prefixes, plural `‌ها`/`‌های`, `‌تر`/`‌ترین`, compounds (`قلبی‌عروقی`, `مرگ‌ومیر`, `به‌طور`) |
| Ezafe after ه | `ـهٔ` (`بازهٔ اطمینان`, `مرحلهٔ 3`), not `ه ی` or `ه‌ی` |
| Letters | Persian `ی` (U+06CC) and `ک` (U+06A9), never Arabic `ي`/`ك` |
| Register | Standard written Persian, plural-polite imperative (`نخورید`, `ببینید`). The «به زبان ساده» line is plain everyday Persian, no HR/RR/OR/CI. Titles keep the "do / do not" form but are verb-final, as Persian syntax needs |
| Chinese institutions | Persian gloss, Chinese in parentheses on first use per chapter: `ادارهٔ کل دولتی نظارت بر بازار چین (国家市场监管总局)` |
| Section / item refs | 第 N 节 → `بخش N`; 第 N 条 → `بند N`; 本节 → `همین بخش` |
| Money | 元 → `یوان` (the translator's note says amounts are in Chinese yuan) |

## Book framework terms

| 中文 | English | فارسی | Count | Note |
|---|---|---|---|---|
| 成本 | Cost | هزینه | 733 | field label |
| 说人话 | In plain terms | به زبان ساده | 677 | field label |
| 收益 | Benefit | فایده | 788 | field label |
| 证据等级 | Evidence grade | سطح شواهد | 682 | field label |
| 来源 | Sources | منابع | — | field label |
| 备注 | Notes | توضیحات | 690 | ⚠ alternative: یادداشت‌ها. I chose توضیحات because «یادداشت» is already used for «یادداشت مترجم» |
| 争议 | Contested | محل اختلاف | 103 | ⚠ alternative: «بحث‌برانگیز». «محل اختلاف» reads as "point of dispute", closer to how the book uses it |
| 反方 | Counter-evidence | نظر مخالف | 8 | |
| 待核实 | To be verified | نیاز به بررسی | 3 | always with literal TODO |
| 受益人 | Beneficiary | ذی‌نفع | 105 | tiers ①–④: خودتان / همسر و خویشاوندان نسبی مستقیم / دوستان، همکاران و خویشاوندان دیگر / غریبه‌ها |
| 万元级 | ~10,000-yuan level | مرتبهٔ ده هزار یوان | — | money-magnitude threshold for «بزرگ»; not «ده‌ها هزار» |
| 口径 | Measure | معیار | 45 | 死亡率/金钱/时间/自由 → مرگ‌ومیر / پول / زمان / آزادی |
| 收益量级 大 / 中 / 小 | Benefit size large / medium / small | اندازهٔ فایده: بزرگ / متوسط / کوچک | — | not «زیاد / کم» |
| 自杀未遂 | suicide attempt | اقدام به خودکشی | — | never «نافرجام», which frames death as success |
| 性价比 | Value for money | ارزش در برابر هزینه | 9 | |
| 反面清单 | The Anti-List | فهرست وارونه | — | chapter 6 title; owner decision 2026-12-24 |
| 本节 | this section | همین بخش | — | |

## Statistics and evidence

| 中文 | English | فارسی | Count | Note |
|---|---|---|---|---|
| 风险 | risk | خطر | 414 | |
| 风险比 (HR) | hazard ratio | نسبت خطر (HR) | 40 | HR stays in Latin in «فایده»; never in «به زبان ساده» |
| 相对风险 (RR) | relative risk | خطر نسبی (RR) | 7 | |
| OR | odds ratio | نسبت شانس (OR) | — | |
| IRR | incidence rate ratio | نسبت نرخ بروز (IRR) | — | |
| 可信范围 / 95% CI | confidence interval | بازهٔ اطمینان | 108 | owner decision 2026-12-24: «بازهٔ», not «فاصلهٔ» |
| 显著 / 不显著 | (not) significant | معنادار / معنادار نیست | 43 | |
| 碰巧 / 偶然 | by chance | تصادفی | 19 | |
| 中位数 | median | میانه | 15 | |
| 人年 | person-years | نفر-سال | 14 | |
| 死亡率 / 总死亡率 | mortality / total mortality | مرگ‌ومیر / مرگ‌ومیر کل | 86 / 25 | |
| 全因死亡 | all-cause death | مرگ‌ومیر از همهٔ علل | 16 | |
| 发病率 | incidence | بروز | 4 | |
| 患病率 | prevalence | شیوع | 5 | |
| 绝对风险 | absolute risk | خطر مطلق | 2 | |
| 证据确定性 / 证据质量 | certainty / quality of evidence | قطعیت شواهد / کیفیت شواهد | 3 / 11 | GRADE: بالا، متوسط، پایین، بسیار پایین |
| 效应量 (d, g) | effect size | اندازهٔ اثر | — | |
| 相关系数 r | correlation coefficient | ضریب همبستگی | — | |
| 混杂 | confounding | عامل مخدوش‌کننده | 1 | |
| 反向因果 | reverse causation | علیت معکوس | — | |

## Study types

| 中文 | English | فارسی | Count | Note |
|---|---|---|---|---|
| 随机分组的对照试验 / 随机对照试验 | randomized controlled trial | کارآزمایی با گروه‌بندی تصادفی و گروه کنترل / کارآزمایی تصادفی‌شدهٔ کنترل‌شده | 38 / 15 | the first is the book's plain wording; the second is the textbook term. RCT stays Latin only where the Chinese has it |
| 荟萃分析 | meta-analysis | فراتحلیل | 45 | |
| 系统综述 | systematic review | مرور نظام‌مند | 26 | |
| 队列 | cohort | پژوهش پیگیری | 8 | the loanword «کوهورت» is avoided in body text, same policy as RU |
| 只记录、不分组的研究 / 观察性 | observational study | مطالعه‌ای که فقط ثبت می‌کند و گروه‌بندی ندارد / مطالعهٔ مشاهده‌ای | 28 / 3 | |
| 病例对照 | case-control | پژوهش مورد-شاهدی | — | |
| 横断面调查 | cross-sectional survey | پیمایش مقطعی | — | |
| 安慰剂 | placebo | دارونما (داروی بی‌اثر) | 31 | gloss «داروی بی‌اثر» where the Chinese glosses 假药 |
| 对照组 | control group | گروه کنترل | 18 | |
| 指南 | guideline | راهنما / راهنمای بالینی | 97 | |
| 共识 | consensus | اجماع | 11 | |
| 预注册 | preregistered | با ثبت پیشاپیش | — | |

## General medicine

| 中文 | English | فارسی | Count | Note |
|---|---|---|---|---|
| 心血管 | cardiovascular | قلبی‌عروقی | 97 | |
| 心梗 / 心肌梗死 | heart attack / myocardial infarction | سکتهٔ قلبی / انفارکتوس میوکارد | 29 / 6 | |
| 卒中 / 中风 | stroke | سکتهٔ مغزی | 33 / 27 | one Persian term for both |
| 高血压 | hypertension | فشار خون بالا | 27 | |
| 血压 / 血糖 / 血脂 | blood pressure / glucose / lipids | فشار خون / قند خون / چربی خون | 75 / 34 / 15 | |
| 糖尿病 | diabetes | دیابت | 49 | |
| 低血糖 | hypoglycaemia | افت قند خون | 9 | |
| 癌症 | cancer | سرطان | 31 | |
| 结直肠癌 | colorectal cancer | سرطان کولورکتال (روده بزرگ) | 12 | |
| 筛查 | screening | غربالگری | 83 | |
| 假阳性 | false positive | مثبت کاذب | 4 | |
| 体检 | health check | چکاپ | 46 | |
| 复查 | re-check / follow-up test | آزمایش دوباره / پیگیری | 46 | |
| 并发症 | complication | عارضه | 17 | |
| 不良反应 / 副作用 | adverse reaction / side effect | عارضهٔ جانبی | 11 / 11 | |
| 骨质疏松 | osteoporosis | پوکی استخوان | 28 | |
| 骨折 | fracture | شکستگی | 109 | |
| 关节炎 / 骨关节炎 | arthritis / osteoarthritis | آرتروز | 5 | |
| 腰痛 | low back pain | کمردرد | 21 | |
| 肾结石 / 胆囊结石 | kidney stone / gallstone | سنگ کلیه / سنگ کیسهٔ صفرا | 10 / 8 | |
| 痛风 / 尿酸 / 痛风石 | gout / uric acid / tophus | نقرس / اسید اوریک / توفوس | 20 / 42 / — | |
| 慢性病 / 慢性肾病 | chronic disease / CKD | بیماری مزمن / بیماری مزمن کلیه | 19 / 5 | |
| 肾功能 / 肝功能 | kidney / liver function | عملکرد کلیه / عملکرد کبد | 9 / 4 | |
| 肥胖 / 超重 | obesity / overweight | چاقی / اضافه‌وزن | 15 / 19 | |
| 久坐 | sedentary | کم‌تحرکی | 9 | |
| 吸烟 / 戒烟 / 饮酒 | smoking / quitting / drinking | سیگار کشیدن / ترک سیگار / مصرف الکل | 43 / 56 / 11 | |
| 青光眼 | glaucoma | گلوکوم (آب سیاه) | 9 | gloss on first use per chapter |
| 近视 / 远视 | myopia / hyperopia | نزدیک‌بینی / دوربینی | 50 / — | |
| 干眼 | dry eye | خشکی چشم | 2 | |
| 电光性眼炎 | welder's flash | برق‌زدگی چشم | — | the usual Iranian name |
| 缺铁性贫血 | iron-deficiency anaemia | کم‌خونی فقر آهن | — | |
| 不宁腿 | restless legs | سندرم پای بی‌قرار | — | |

## Mental health

| 中文 | English | فارسی | Count | Note |
|---|---|---|---|---|
| 抑郁 / 焦虑 | depression / anxiety | افسردگی / اضطراب | 50 / 20 | |
| 自杀 / 自杀念头 | suicide / suicidal ideation | خودکشی / افکار خودکشی | 144 | |
| 精神科 | psychiatry | روان‌پزشکی (روان‌پزشک) | 26 | |
| 临床心理科 / 心理 | clinical psychology / psychological | روان‌شناسی بالینی / روانی | 93 | |
| 精神障碍 | mental disorder | اختلال روانی | — | |
| 性取向矫正 | conversion therapy | «اصلاح» گرایش جنسی | — | ⚠ in quotes, as in the Chinese; the clinical term «درمان تبدیلی» is not in common use |
| 戒色 | "quitting lust" (NoFap) | ترک شهوت | — | ⚠ a Chinese internet movement; no settled Persian term |

## Medicines and supplements

| 中文 | English | فارسی | Count | Note |
|---|---|---|---|---|
| 处方 / 处方药 / 非处方 | prescription / Rx drug / OTC | نسخه / داروی نسخه‌ای / داروی بدون نسخه | 68 / 43 / 12 | |
| 剂量 / 过量 | dose / overdose | دوز / مصرف بیش از حد | 37 / 10 | |
| 医嘱 / 按医生说的 | doctor's orders / per doctor | دستور پزشک / طبق دستور پزشک | 22 | |
| 主治医生 | attending physician | پزشک معالج | 3 | |
| 停药 | stopping medication | قطع دارو | 18 | |
| 维生素 / 补充剂 | vitamin / supplement | ویتامین / مکمل | 33 / 5 | |
| 保健品 / 保健食品 | health supplement / health food (regulatory category) | مکمل سلامت | 18 / 9 | ⚠ 保健食品 is a Chinese regulatory class; Iran uses «مکمل غذایی». First use per chapter carries `(保健食品)` |
| 膏方 / 滋补品 | TCM herbal paste / tonic | معجون گیاهی / فرآوردهٔ مقوی | — | ⚠ |
| 补肾 | "kidney tonic" (TCM) | تقویت کلیه | — | ⚠ needs a decision: leave in quotes, or add a one-line gloss in the translator's note that in Chinese folk medicine this is about sexual vigour |
| 偏方 | folk remedy | نسخهٔ عامیانه | 4 | |
| 益生菌 / 抗生素 | probiotic / antibiotic | پروبیوتیک / آنتی‌بیوتیک | 4 / 13 | |
| 别嘌醇 | allopurinol | آلوپورینول | — | INN names transliterated as in Iranian pharmacy usage |

## Emergencies and first aid

| 中文 | English | فارسی | Count | Note |
|---|---|---|---|---|
| 急救 | first aid / emergency care | کمک‌های اولیه / فوریت پزشکی | 63 | |
| 急诊 | emergency department | اورژانس | 46 | |
| 当天 / 立即 / 马上 | same day / immediately / right away | همان روز / فوراً / بی‌درنگ | 46 / 38 / 21 | safety wording, never weakened |
| 心脏骤停 | cardiac arrest | ایست قلبی | 10 | |
| 心肺复苏 (CPR) | CPR | احیای قلبی‌ریوی (CPR) | 24 | |
| AED / 除颤 | AED / defibrillation | دستگاه شوک خودکار (AED) / شوک دادن | 1 | ⚠ alternative: «دفیبریلاتور خودکار خارجی»; I prefer the plain «دستگاه شوک» |
| 出血 / 止血 | bleeding / stopping bleeding | خونریزی / بند آوردن خونریزی | 47 / 26 | |
| 中毒 / 一氧化碳 | poisoning / carbon monoxide | مسمومیت / مونوکسید کربن | 29 / 17 | |
| 过敏 / 过敏性休克 | allergy / anaphylaxis | حساسیت / شوک آنافیلاکتیک | 38 / 8 | |
| 癫痫 | epilepsy, seizure | صرع / تشنج | 2 | |
| 溺水 / 烧伤 | drowning / burn | غرق‌شدگی / سوختگی | 13 / 2 | |

## Life stages

| 中文 | English | فارسی | Count | Note |
|---|---|---|---|---|
| 孕妇 / 怀孕 | pregnant woman / pregnancy | زن باردار / بارداری | 19 | |
| 新生儿 / 婴儿 / 婴幼儿 | newborn / infant / infants and toddlers | نوزاد / شیرخوار / نوزادان و کودکان خردسال | 35 / 88 | |
| 儿童 | child | کودک | 84 | |
| 老人 | older person | سالمند | 112 | |
| 疫苗 / 接种 | vaccine / vaccination | واکسن / واکسیناسیون | 95 / 23 | |

## China-specific institutions (gloss, Chinese in parentheses on first use)

| 中文 | فارسی | Note |
|---|---|---|
| 医保 | بیمهٔ درمانی پایه (医保) | 117 uses; meaning, not transliteration (owner decision 2026-12-24) |
| 社保 | تأمین اجتماعی (社保) | |
| 低保 | کمک‌هزینهٔ حداقل معیشت (低保) | meaning, not transliteration (owner decision 2026-12-24) |
| 户口 | ثبت سکونت خانوار، هوکو (户口) | |
| 公积金 | صندوق پس‌انداز مسکن (公积金) | |
| 疾控中心 | مرکز کنترل و پیشگیری بیماری چین (疾控中心) | |
| 国家卫健委 | کمیسیون ملی بهداشت (国家卫健委) | |
| 国家市场监管总局 | ادارهٔ کل دولتی نظارت بر بازار چین (国家市场监管总局) | |
| 国家基本公共卫生服务项目 | برنامهٔ ملی خدمات پایهٔ بهداشت عمومی | |
| 派出所 | کلانتری محل (派出所) | |
| 居委会 / 村委会 | کمیتهٔ ساکنان محله / شورای روستا | |
| 人社局 | ادارهٔ منابع انسانی و تأمین اجتماعی | |
| 劳动仲裁 | داوری اختلافات کار | |
| 法律援助 | معاضدت حقوقی | |
| 河南 / 广东 / 广州 / 重庆 / 北京 | هنان / گوانگدونگ / گوانگجو / چونگ‌چینگ / پکن | usual Persian spellings |

## Localisation: emergency numbers (translator's-note blocks only)

The Chinese number stays in the text; the Iranian equivalent goes only in the chapter's `> یادداشت مترجم` block.

| China | Service | Iran | Status |
|---|---|---|---|
| 120 | medical emergency | 115 | given by owner |
| 119 | fire | 125 | given by owner |
| 110 | police | 110 | given by owner (same digits) |
| 12356 | mental-health crisis line | — | Iran in the translator's note: 123 (social emergency, 24/7, free) and 1480 (counselling, 08:00-24:00), owner decision 2026-12-24; from behzisti.ir news in search results, the pages themselves would not load: https://www.behzisti.ir/news/204883 https://www.behzisti.ir/news/151538 |
| 12355 | youth helpline | — | Iran in the translator's note: 123 (social emergency, 24/7, free) and 1480 (counselling, 08:00-24:00), owner decision 2026-12-24; from behzisti.ir news in search results, the pages themselves would not load: https://www.behzisti.ir/news/204883 https://www.behzisti.ir/news/151538 |
| 12308 | consular protection | — | not localised; it is a Chinese consular line |
