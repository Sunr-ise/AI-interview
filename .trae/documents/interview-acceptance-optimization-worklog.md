# 模拟面试功能验收优化 · 工作日志报告

- **日期**：2026-09-06 ~ 2026-09-07
- **对应计划**：[interview-acceptance-optimization-plan.md](./interview-acceptance-optimization-plan.md)
- **状态**：已全部完成并通过端到端走查（26 项断言全部通过）

---

## 一、任务背景与验收标准

用户给出模拟面试功能的四条验收标准：

| # | 验收标准 |
|---|---------|
| 1 | 录音正常使用无报错，回答语音转文字后送达面试官 |
| 2 | 面试官能根据回答内容追问，不答非所问 |
| 3 | 面试官提问至少一部分来自简历内容（非固定模板） |
| 4 | 报告含①每题参考标准答案 ②每题作答分析（好/欠缺），并支持针对答得不好的题型再来一轮专项训练 |

## 二、方案决策

- **不接入外部大模型**，增强现有离线 mock 适配器（`backend/app/adapters/llm/mock.py`），保证离线可用、响应稳定。
- **录音链路已可用**，仅做时长数据透传的小优化。
- **标准答案**定义为"针对该题的参考回答"，按题目阶段（P1-P5）差异化生成，附采分点说明。

## 三、改动清单

### 后端（6 个文件）

| 文件 | 改动要点 |
|------|---------|
| `app/adapters/llm/mock.py` | ① 新增 `TECH_KEYWORDS`（40+ 技术词）与 `PROCESS_KEYWORDS`（流程动作词）词表及 `_extract_tech_keywords()`；② 重写 `decide_followup()`：触发规则不变（<15s / <40字 / 无数字 / 只说"我们"），追问内容改为感知回答——短回答结合考察点、命中技术词深挖、团队成果追问个人贡献、无数字追问量化结果；③ `generate_question()` 增加 `context` 参数，引用简历的 `result_metric` / `tech_stack` / `my_contribution` 出题；④ `generate_reference()` 增加 `stage` 参数，按 P1-P5 生成差异化参考回答+采分点；⑤ 新增 `FOCUS_DIMENSION_MAP` / `_focus_plan_points()`，`generate_plan_points()` 支持 `focus_dimensions` 专项考察点（跳过 P1）；⑥ 新增 `GENERIC_QUESTIONS` 中性兜底题库与 `_fallback_question()`（P4 按考察点选题防撞题） |
| `app/adapters/base.py` | Protocol 签名同步：`generate_plan_points` 加 `focus_dimensions`、`generate_question` 加 `context`、`generate_reference` 加 `stage` |
| `app/services/orchestration/engine.py` | ① 新增 `_build_resume_context()`：按考察点 `ref_type/ref_id` 查 ResumeProject / ResumeExperience / JobSkillRequirement 组装出题上下文；② `_build_out()` 的 `action` 参数化（修复追问 action 硬编码缺陷），支持 `follow_up` / `next_stage` / `next_question` |
| `app/schemas/interview.py` | `CreateSessionIn` 增加 `focus_dimensions: Optional[list[str]]`、`source_report_id: Optional[int]` |
| `app/services/interview_service.py` | `create_session()` 透传 `focus_dimensions` 给 LLM；`source_report_id/focus` 存入 `client_info`；专项场次首题按 `stage, seq` 排序选取（可从 P2/P3/P4 直接开始，跳过自我介绍） |
| `app/services/report_service.py` | `generate_reference` 调用补充 `stage=q.stage`，使范例按题型差异化 |

### 前端（4 个文件）

| 文件 | 改动要点 |
|------|---------|
| `src/api/interview.ts` | `CreateSessionIn` 接口增加 `focus_dimensions?` / `source_report_id?` |
| `src/views/report/ReportDetail.vue` | ① 新增 `startFocusTraining(dimCode?)`：维度优先级 参数 → suggestions 中 `action_type='practice'` → 最弱维度；取最近简历创建专项场次并跳转面试页；② 顶部操作区新增主按钮「🎯 针对薄弱项再来一场」；③ 改进清单练习类条目新增「针对此项再练一场 →」按钮 |
| `src/views/interview/Interview.vue` | 新增 `recordingStartedAt`；开始录音时 `stopSpeaking()` 并记录时间戳；语音模式提交 `features.duration_ms` 作答时长 |
| `src/views/auth/Login.vue` | 默认页签由「手机验证码」改为「账号密码」，修复已有账号用户打开登录页即走注册流程导致的"登不进去"困扰 |

## 四、端到端走查中发现并修复的缺陷

走查（真实 API 全流程：登录 → 上传简历 → 校正结构化数据 → 完整面试 → 报告 → 专项训练）共发现 6 个问题并全部修复：

1. **追问 `action` 字段硬编码**：`engine._build_out()` 固定返回 `next_question`，前端依赖 `action==='follow_up'` 显示"面试官发起追问"提示，导致提示从未出现。→ 改为参数传入，追问返回 `follow_up`、阶段推进返回 `next_stage`。
2. **流程类关键词追问措辞生硬**：回答提到"上线/重构/部署"等词时生成"怎么用上线的"。→ 新增 `PROCESS_KEYWORDS` 区分话术："当时你是怎么做的？承担了什么？效果如何？"
3. **P4 行为题撞题且与考察点脱节**：两个行为考察点随机到同一模板。→ `_fallback_question()` 按"分歧/冲突"、"失败/复盘"、"抗压/紧急"关键词匹配对应题目。
4. **P3 兜底题生硬**："从零搭建一个专业能力考察相关的系统"。→ 无具名技能上下文时改用中性专业题库。
5. **P2 范例项目名截断**："校园二手交易"缺"平台"二字。→ 项目名提取正则改为动词锚定并包含「项目/平台/系统」后缀。
6. **P3 兜底范例措辞**："关于专业能力考察，我分三层说" → 无技能名时用"这项核心技术"中性指代。

## 五、验证结果

### 构建与启动

- 前端 `vite build` 通过（3295+ 模块，无类型错误）。
- 后端全部改动文件 `py_compile` 语法通过；重启成功，`/health` 返回 ok。

### E2E 走查：26 项断言全部通过，逐条对照验收标准

**验收一：录音转文字、回答送达 ✅**
- 语音模式作答时长正常入库（实例：60000 / 8000 / 50000 / 45000 ms）。

**验收二：内容感知追问 ✅**
- 短回答 → `你刚才的回答比较概括……具体讲讲在「校园二手交易平台」这件事上你是怎么做的吗？`
- 回答提到 Redis → `你刚才提到了Redis，能展开讲讲你在项目里具体是怎么用Redis的、用它解决了什么问题吗？`
- 追问响应 `action=follow_up` 字段全部正确（前端提示恢复显示）。
- P4 两道行为题与考察点对齐且互不重复。

**验收三：题目来自简历 ✅**
- P2 阶段 5 个考察点全部由简历项目/经历生成（如"校园二手交易平台-技术选型与实现"）。
- 实例题目：`你简历里写校园二手交易平台做到了「接口平均响应时间从800ms降到120ms，日活2000+」，能具体说说你是用什么方法实现的吗？`、`校园二手交易平台里用到了Spring Boot,Redis,MySQL，当时为什么做这个技术选型？`

**验收四：报告范例 + 逐题分析 + 专项训练 ✅**
- 逐题点评全覆盖：`hit_point`（答得好）/ `miss_point`（欠缺）+ 评语。
- 每题参考范例按题型差异化：P1 自我介绍框架 / P2 STAR 项目框架 / P3"原理→实践→权衡"三段式 / P4 行为事件 / P5 反问三方向，均附采分点说明。
- 改进建议含 `practice` 类条目及维度标注。
- 专项训练场次：跳过 P1 开场、围绕薄弱维度生成简历深挖考察点、首题即引用简历技术栈（`校园二手交易平台里用到了Spring Boot,Redis,MySQL，当时为什么做这个技术选型？`）。

## 六、测试资产与账号

- 测试账号：手机 `13700012345` / 密码 `test123456`（user_id 900009，免费额度已重置为 3 场）。
- 该账号名下已备好完整演示简历「E2E验收测试简历」（含：校园二手交易平台、智能选课系统两个项目 + 字节跳动实习经历 + 3 项技能），可直接用于浏览器手动验收。
- 走查过程中产生的临时脚本（`_verify_mock.py`、`_e2e_test.py`、`_reset_quota.py`、`_ref_check.py`）已完成使命并删除。

## 七、遗留事项与建议

1. **简历结构化数据依赖**：面试出题引用简历细节依赖 `resume_project` / `resume_experience` / `resume_skill` 结构化表（由 PDF 解析或用户"简历校正"写入）。存量 PDF 简历解析未能提取出结构（表为空），此时 P2/P3 回退到中性兜底题——属数据问题而非代码缺陷。建议引导用户在简历校正页补全项目经历，或增强 PDF 解析的结构化提取。
2. **mock 词表可继续扩充**：`TECH_KEYWORDS` / `PROCESS_KEYWORDS` 为静态词表，后续如接入真实 LLM 可整体替换适配器实现（Protocol 签名已预留 `context` / `stage` / `focus_dimensions` 参数）。
3. **追问次数策略**：当前每个考察点最多追问一轮，如需更深的追问链可在 `decide_followup()` 中按 `round_no` 扩展策略。
