# label_codebook.md — protocol_frozen_v1 (FROZEN)
version: v1
frozen_date_utc: 2026-08-09T00:20:00Z
## 0. 定位
本手册定义每条人工（AI 代理）复核记录的字段与取值。标注者只查看最小必要上下文：
目标文书、相关影像印象、关键住院时间线、结构化时间戳；不得查看模型预测或候选来源标签（S1-S4 状态隐藏）。
## 1. 记录结构（每份标注 = 一条记录）
| 字段 | 取值 | 说明 |
|---|---|---|
| local_patient_id | int | 患者 |
| local_encounter_id | int | 索引住院 |
| local_document_id | str | 目标文书（文书级抽取标注时） |
| label_unit | patient_admission / document | 患者级索引住院 或 文书级语义抽取 |
| T1_status | positive / negative / unmentionable / indeterminate | 主目标：索引住院期间明确胆石语义 |
| T1_subtypes | S1..S7 集合 | 亚型轴多选 |
| T2_status | active / resolved / inactive / indeterminate | 次目标：出院时活动性 |
| assertion | POSITIVE/NEGATIVE/INDETERMINATE/CONDITIONAL/UNABLE | 最强断言 |
| temporality | CURRENT/RECENT_PRIOR/REMOTE_HISTORY/RESOLVED_DURING/FUTURE/UNKNOWN | 最强时态 |
| experiencer | PATIENT/OTHER/UNKNOWN | 体验者 |
| postop | NONE/PRE_OP/POST_CHOLECYSTECTOMY/POST_EXPECTED_CHANGE/RESIDUAL_RECURRENT/UNKNOWN | 术后轴 |
| presentation | SYMPTOMATIC/ASYMPTOMATIC/INCIDENTAL/UNSPECIFIED | 呈现轴 |
| evidence_snippet | 去标识后的短证据片段（仅内部，不发布） | 支持判断的原文 |
| undecidable | TRUE/FALSE | 是否不可判定 |
| undecidable_reason | 缺失文书/影像质量/矛盾/技术问题 | 不可判定原因 |
| confidence | high/medium/low | 标注者置信 |
## 2. T1 判定规则（主映射）
- T1_status = positive 当且仅当: 存在 assert_POSITIVE 实体，且 temporality ∈ {CURRENT, RESOLVED_DURING}，且 experiencer ∈ {PATIENT, UNKNOWN}，且非单纯术后（postop != POST_CHOLECYSTECTOMY 无残余语境）
- RESOLVED_DURING 仍为 positive（结石住院中取出/排出），T2 记为 resolved
- T1_status = negative 仅当: 有判断能力的明确否定（scoped NEGATIVE），无任何阳性实体
- 未提及胆石 → unmentionable（独立类，不是 negative）
- 仅历史（REMOTE_HISTORY）/仅术后 → 相应编码，不是 negative
- 仅 probable/条件性 → INDETERMINATE 类处理，不并入 positive（主映射）
## 3. 亚型判定
- 多亚型可并存（如 GB_CALCULUS + CALCULOUS_CHOLECYSTITIS）
- 部位与断言必须在同一断言范围（如 "CBD stone" 只标 S2 不标 S1）
- 胆道扩张不自动等同 S2；需明确结石位于胆管
- 无结石的胆囊炎：不标 S5，可标 context_cholecystitis（单独字段）
- SLUDGE 单独标注，不并入 S1
## 4. 否定与范围
- "No gallstones." → assertion=NEGATIVE, scope=GB, 有判断能力
- "No evidence of cholelithiasis in the visualized bowel." → 否定但范围受限（bowel 非胆道），须标 scope_limited
- "No acute cholecystitis" → 否定的是胆囊炎非胆石；不构成 S8
- 否定目标不明确（"not identified" 无部位）→ NEGATIVE but scope_unclear → 归入不确定类处理
## 5. 术后
- "Status post cholecystectomy" 无残余语境 → postop=POST_CHOLECYSTECTOMY, 无 S1 实体
- "Residual CBD stone post ERCP" → postop=RESIDUAL_RECURRENT + S2 实体（当前性）
- 术前文书（如 ERCP 前超声）→ PRE_OP
## 6. 判定优先级
- 矛盾文档: 以目标文书中最强且范围明确者为准；无法裁决 → undecidable=TRUE
- 复制粘贴/模板: 若历史段被复制进当前文书且无当前证据 → temporality 按文本实际断言，无法分辨时按 undecidable 处理并记录
## 7. 质量门槛
- 培训集: 30 例预标注 + 校准（kappa >= 0.8 后进入正式标注）
- 报告 Cohen kappa 与 CI（仅描述一致性，不替代真值）
