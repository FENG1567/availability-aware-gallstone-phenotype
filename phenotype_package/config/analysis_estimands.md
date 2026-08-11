# analysis_estimands.md — protocol_frozen_v1
# 生成时间 UTC: 2026-08-09T00:20:00Z | 版本: v1 (FROZEN)
## 0. 冻结声明
本文件与 ontology.yaml/json、index_window.yaml、label_codebook.md、icd_concept_sets、procedure_anchors、claims_ladder.md
在查看任何独立测试结果之前全部冻结为 protocol_frozen_v1。任何修订必须产生新版本 (v2...)，旧版本保留并附变更说明。
## 1. 目标人群与单位
- 目标人群: MIMIC-IV 成年住院患者（anchor_age >= 18 语义；anchor_age 为"去标识后入院时近似年龄"，不做真实日历年龄推算）
- 主分析单位: 患者级索引住院（每名患者仅一个索引住院，患者只落入一个分割）
- 次级单位: 文书级（仅用于语义抽取评价，如 assertion 识别、亚型抽取，不替代患者级性能）
- 选择路径层: (a) 有目标文本层（索引窗口 >=1 份目标文书）为主分析人群；(b) 无目标文本层为选择偏差层，单独报告，不默认为阴性
## 2. 时间目标（冻结）
### 2.1 T1（主目标）: 索引住院期间任一时点明确胆石语义
- 定义: 索引住院（admittime..dischtime，含边界）内任意目标文书中，存在 assertion=肯定 且 temporality∈{当前, 住院中已解决} 的胆石实体（任一亚型轴）
- 已解决规则: 结石在住院中取出/排出（含 ERCP 取石、胆囊切除术后）仍为 T1 阳性；temporality=住院中已解决
- 阳性条件（主映射）: 明确肯定 + 当前/索引住院内；probable/未提及/历史/单纯术后/不可判定 → 非阳性（分别归入相应层，不强塞阴性）
### 2.2 T2（次目标）: 出院时活动性状态
- 定义: 出院时点胆石是否仍为活动性（阳性且 temporality=当前）对 T2=active；住院中已解决对 T2=resolved；其余按 assertion/temporality 归入 inactive/indeterminate
- T2 仅作描述性报告，不作主分析结局
## 3. 索引住院定义（冻结）
- 预定义观察期: MIMIC-IV 全可用历史（数据覆盖期内全部住院）
- 索引住院 = 满足任一候选来源（S1 放射规则 / S2 出院文本规则 / S3 ICD 概念集 / 手术锚点）的首个住院（按 admittime 升序）
- 同日多条记录定序规则（固定）:
  1) 放射报告按 charttime 升序；charttime 缺失时按 storetime；两者均缺则排最后并按 hashed local_document_id 稳定排序
  2) 出院文书按 note_seq 升序（note_seq 字段）；缺失则排最后
  3) 跨类型同日: 文本先于代码（可审计原则），同类型按上述规则
- 患者级去重: 同一 local_patient_id 全部住院/文书/代码/手术只落一个分割
## 4. 主时间窗口（冻结）
- 主窗口: 索引住院 admittime 至 dischtime（含边界）
- 放射检查纳入: charttime/storetime 在窗口内
- 出院文本纳入: note 关联 local_encounter_id=索引 local_encounter_id
- ±24/48/72h 窗口扩展仅作为敏感性分析，不得事后挑选最佳窗口；所有窗口版本在冻结时定义
## 5. 映射（冻结）
### 5.1 主映射（primary）
- 阳性: 明确肯定 (assertion=positive, definite) 且 temporality∈{当前, 住院中已解决}
- 阴性: 有判断能力的明确否定（assertion=negative 且否定目标明确）
- 非阳性(非阴性)中间类: probable/未提及/历史/单纯术后/不可判定 → 分别编码，不并入阳性也不并入阴性
### 5.2 宽松映射（sensitivity）
- probable 并入阳性；其余与主映射一致
### 5.3 边界分析（boundary）
- 未提及/不可判定单独处理：分别作为独立层报告（best-case/worst-case 界限）
- 不可判定最有利/最不利界限用于敏感性分析
## 6. 估计量（Estimands）
### E1 主估计量
- 估计方法: 分层抽样（四象限文本±/ICD±）双盲复核；逆概率加权（IPW）还原目标人群；Wilson CI
- 分层: 年龄段 / 性别 / race / anchor_year_group / 文书类型可得性 / 亚型
### E2 时间外稳健性
- 较早 vs 较晚 anchor_year_group 的性能差与 CI（不预设稳定）
### E3 ICD 不一致性
- ICD 概念集 vs 代理标准的 2x2/多分类交叉表；McNemar/成对比例差 CI；错误类型归因
### E4 可移植性
- eICU/NWICU/SICdb 结构化 ICD 概念集可执行性、字段映射、队列规模（非文本性能）
### E5 选择偏差
- 从数据库住院 → 有目标文本 → 候选阳性 → 抽中复核 → 可判定 的流图；SMD 描述；IPW
### 敏感性
- ±24/48/72h 窗口；仅放射/仅出院/复合；宽松映射；排除术后/既往史；不可判定界限；缺失文本层；权重截断
## 7. 禁止表述（claims_ladder 摘要）
- 禁止: 临床金标准/医生复核/专家共识；真实漏诊率/编码敏感度；外部泛化；因果/公平性归因
- 允许: 相对代理参考标准的性能；来源不一致性；概念集可移植性；选择路径描述
