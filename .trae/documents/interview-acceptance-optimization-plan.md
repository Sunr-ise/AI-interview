# 面试功能验收达标优化方案

## Context

四条验收标准的现状排查结论（AI_PROVIDER=mock，按用户确认**增强现有 mock**，不接外部大模型）：

1. **录音转文字**：✅ 已达标。Web Speech API 录音、转写、提交链路经用户确认可正常使用。仅补一个小优化：语音作答提交时把录音时长带给后端（影响评分启发式），不做其他改动。
2. **追问内容不相关（核心问题）**：`MockLLM.decide_followup` 触发规则正常，但追问问题从固定列表 `FOLLOWUP_QUESTIONS` **随机抽取**，与用户回答内容无关 → 表现为答非所问。
3. **简历出题（部分缺失）**：考察点清单已按简历项目/经历生成（source="resume"），但出题函数 `generate_question` 只收到考察点名称，**拿不到简历明细**（技术栈/成果/职责），题目只能套固定模板，无法问出"你简历里写首屏加载从3.2s降到1.1s，怎么做到的"这种问题。
4. **报告（两点缺失）**：
   - 逐题点评（亮点/不足/点评）✅ 已有并在报告页展示；
   - "标准答案"当前所有题目共用一个通用 STAR 模板（`generate_reference` 收到了题目内容却没用），需改为**针对每道题生成参考回答范例**；
   - 改进清单有 `action_type="practice"` 数据但前端**没有操作按钮**，无法发起针对性训练。

## 实施步骤

### 步骤 1：追问内容感知 —— `backend/app/adapters/llm/mock.py`

重写 `decide_followup` 中追问问题的生成方式（触发规则不变：时长<15s/字数<40/无数字/只说"我们"），问题文本改为按回答内容构造：

- 回答过短：结合**当前考察点**问——"关于{exam_point}，能结合你自己的实际经历举一个具体例子吗？"
- 回答中命中技术关键词（内置常见词表：Redis/MySQL/Vue/React/并发/性能/算法等 30+ 词）：追问该词——"你刚才提到了{kw}，能展开讲讲你在项目里具体怎么用它、解决了什么问题吗？"
- 提到项目但无量化数据：追问——"这件事最终的效果怎么样？有没有可以量化的数据，比如提升了多少、覆盖多少用户？"
- 只说"我们"未说"我"：保留"其中你具体负责哪一块？"
- 关键词提取在 `mask()` 脱敏后的文本上进行，不泄露 PII。

### 步骤 2：出题注入简历细节

**`backend/app/services/orchestration/engine.py`** `_gen_question_for_plan_point`：
- 按 `plan_point.ref_type/ref_id` 查明细组装 context：
  - `project` → ResumeProject：project_name / tech_stack / result_metric / my_contribution
  - `experience` → ResumeExperience：company_name / position_name / description
  - `requirement` → JobSkillRequirement：require_name
- 调用签名改为 `llm.generate_question(plan_point, persona, difficulty, asked, context=ctx)`（context 默认 None，兼容其他调用方）

**`backend/app/adapters/llm/mock.py`** `generate_question`：
- 有 result_metric："你简历里写{project_name}做到了{result_metric}，能具体说说你是用什么方法实现的吗？"
- 有 tech_stack："{project_name}里用到了{tech_stack}，当时为什么做这个技术选型？遇到过什么坑？"
- 经历类："你在{company_name}做{position_name}期间，最能体现你能力的一件事是什么？"
- JD 技能类："岗位要求{require_name}，你在哪个项目里实际用过？掌握到什么程度？"
- 无 context 回退现有模板。

### 步骤 3：按题型生成参考回答 —— `mock.py` `generate_reference`

利用已传入的 question_content + exam_point，按题目阶段/关键词产出**针对性范例**（均为高分回答框架，保留【请补充：真实数据】占位）：

- **P1 自我介绍**：一句话定位 + 两个与岗位匹配的亮点 + 求职动机的完整范例
- **P2 项目题**：识别题目中的项目名，产出该项目的 STAR 范例（背景目标→个人三项行动→量化结果），explanation 说明项目题采分点（个人贡献/技术决策/量化结果）
- **P3 技能题**：识别技能名，产出"原理理解→项目实践→方案权衡"三段式范例，说明采分点（深度/实践/边界）
- **P4 行为题**：按题目方向（冲突/抗压/失败）产出对应行为事件 STAR 范例，说明采分点（真实细节/反思）
- **P5 反问题**：给出 3 个高质量反问范例（团队现状/成长路径/业务挑战），说明反问采分点
- explanation 统一说明该题型的答题要点，满足"标准答案+为什么这样答"。

### 步骤 4：针对性训练（再来一场）

- **`backend/app/schemas/interview.py`** `CreateSessionIn` 增加：`focus_dimensions: Optional[list[str]] = None`、`source_report_id: Optional[int] = None`
- **`interview_service.create_session`**：透传给 `generate_plan_points(..., focus_dimensions=...)`
- **`mock.py` `generate_plan_points`**：收到 focus_dimensions 时生成 4-6 个专项考察点（维度→阶段映射：experience_evidence→P2 项目深挖、professional_depth→P3 技能、logic_clarity→P3+结构化追问、speech_delivery/resilience→P4 行为、professionalism→P5 反问），跳过 P1 开场
- **`frontend/src/api/interview.ts`**：创建场次类型增加 focus_dimensions / source_report_id
- **`frontend/src/views/report/ReportDetail.vue`**：
  - 改进清单中 `action_type==='practice'` 的建议项加按钮"针对此项再练一场 →"
  - 报告顶部加主按钮"针对薄弱项再来一场"（取 priority=1 建议的 dimension_code）
  - 点击后用用户最近一份简历 + 原岗位（可取 report.job_target_id）创建专项场次，成功跳转 `/interview/{id}`；无简历时提示先上传简历

### 步骤 5：录音时长小优化 —— `Interview.vue`

- 语音模式提交时 features 带上 `duration_ms`（录音开始→提交的时间差）；录音开始时停止 TTS 播放。不改动录音/识别/错误提示逻辑（已验收可用）。

## 验证

1. 手动重启后端 uvicorn；前端 `npm run build` 通过
2. 端到端走查：
   - 新面试首题/简历阶段题目中出现简历的项目名、技术栈或成果数据
   - 故意答一句很短的话 → 追问包含当前考察点关键词；回答中提到"Redis" → 追问包含 Redis
   - 语音模式答题提交正常，报告中该题时长不为 0
   - 结束面试生成报告：逐题回顾中每题"优化范例"内容随题型不同（项目题是 STAR、技能题是三段式、反问题是反问范例）
   - 改进清单点"针对此项再练一场" → 新场次题目围绕薄弱维度
3. 数据库抽查：`interview_question.content` 含简历细节；`answer_reference.optimized_answer` 按题型差异化

## 涉及文件

| 文件 | 改动 |
|------|------|
| `backend/app/adapters/llm/mock.py` | 追问内容感知；出题使用简历 context；参考回答按题型；plan_points 支持 focus |
| `backend/app/services/orchestration/engine.py` | 出题前查简历明细组装 context |
| `backend/app/schemas/interview.py` | CreateSessionIn 增加 focus 字段 |
| `backend/app/services/interview_service.py` | create_session 透传 focus |
| `frontend/src/api/interview.ts` | 创建场次类型增加 focus 字段 |
| `frontend/src/views/report/ReportDetail.vue` | 针对性训练按钮与跳转逻辑 |
| `frontend/src/views/interview/Interview.vue` | 录音时长提交、录音时停 TTS（小改） |

## 风险

- mock 关键词/模板方案可稳定保证"追问引用回答、题目引用简历、范例对应题型"，满足验收；未来接入真实 LLM 时 context 参数已预留。
- 专项训练同样走额度扣减（check_and_deduct），符合产品规则。
