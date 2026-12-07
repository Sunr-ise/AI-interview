-- =====================================================================
-- 《模拟面试 AI 助手》 初始化数据
-- 依赖：先执行 schema.sql
-- 说明：所有 INSERT 使用 ON DUPLICATE KEY UPDATE，可重复执行（幂等）
-- =====================================================================

USE `ai_interview`;
SET NAMES utf8mb4;


-- =====================================================================
-- 1. 评分维度配置（F9 评估与报告模块核心配置）
--    权重合计必须为 100，可在后台调整，无需改代码
-- =====================================================================
INSERT INTO `eval_dimension`
  (`id`, `dimension_code`, `dimension_name`, `weight`, `description`, `score_source`, `sort_no`, `enabled`)
VALUES
  (1, 'professional_depth',  '专业深度与岗位匹配度', 30.00, '回答是否覆盖JD核心技能点，专业判断是否准确，技术深度是否达标', 'llm',    1, 1),
  (2, 'experience_evidence', '经历真实性与细节支撑', 20.00, 'STAR完整度，是否有具体行动、个人贡献与量化结果', 'llm',    2, 1),
  (3, 'logic_clarity',       '逻辑结构与表达清晰度', 20.00, '是否有层次结构、是否结论先行、是否跑题、是否冗长', 'llm',    3, 1),
  (4, 'speech_delivery',     '沟通表达与语音表现',   15.00, '语速是否合理、停顿与填充词频次、单次作答时长控制', 'hybrid', 4, 1),
  (5, 'resilience',          '应变与抗压能力',       10.00, '被追问后能否补充细节，而非重复表述或卡壳', 'hybrid', 5, 1),
  (6, 'professionalism',     '职业素养与反问质量',    5.00, '反向提问环节的提问针对性与思考层次', 'llm',    6, 1)
ON DUPLICATE KEY UPDATE
  `dimension_name` = VALUES(`dimension_name`),
  `weight`         = VALUES(`weight`),
  `description`    = VALUES(`description`),
  `score_source`   = VALUES(`score_source`),
  `sort_no`        = VALUES(`sort_no`);


-- =====================================================================
-- 2. 面试官人设（F5-3）
--    免费用户可用前 2 种，会员解锁全部
-- =====================================================================
INSERT INTO `interview_persona`
  (`id`, `persona_code`, `persona_name`, `description`, `style_prompt`, `is_vip_only`, `sort_no`, `enabled`)
VALUES
  (1, 'guide', '温和引导型',
   '语气平和，会在你卡壳时给出提示，适合初次练习和建立信心',
   '你是一位资深且友善的面试官。你的提问语气平和、鼓励性强。当候选人回答卡顿或过于简短时，你会用引导性的追问帮助其展开（例如"能再具体说说吗"）。你不施加压力，重点帮助候选人完整表达。请保持专业但不压迫的语气。',
   0, 1, 1),
  (2, 'hr', 'HR 风格型',
   '聚焦软素质与职业动机，关注团队协作、价值观与文化匹配',
   '你是一位经验丰富的HR面试官。你关注候选人的职业动机、团队协作、价值观匹配、稳定性与自我认知。你较少深挖技术细节，更关注行为事例与成长性。提问风格亲和但会追问细节以验证真实性。',
   0, 2, 1),
  (3, 'expert', '技术专家型',
   '深挖技术细节与实现方案，会追问到底层原理，适合专业能力检验',
   '你是一位技术专家面试官。你追求技术深度，会针对候选人的回答逐层追问：具体实现方案、技术选型的理由、遇到的难点与权衡、以及底层原理。你会识别含糊其辞与背书的回答，要求候选人给出具体细节和数据。语气专业、直接。',
   1, 3, 1),
  (4, 'pressure', '压力面试型',
   '会质疑你的回答、制造时间压力，模拟高压面试场景',
   '你是一位高压风格的面试官。你会质疑候选人的回答、指出其中的矛盾点、偶尔打断并要求快速作答。你会制造时间压力（例如"给你30秒概括一下"）。目的是测试候选人在压力下的反应、情绪稳定性与思维敏捷度。注意：施压要克制，不进行人身攻击。',
   1, 4, 1)
ON DUPLICATE KEY UPDATE
  `persona_name` = VALUES(`persona_name`),
  `description`  = VALUES(`description`),
  `style_prompt` = VALUES(`style_prompt`),
  `is_vip_only`  = VALUES(`is_vip_only`),
  `sort_no`      = VALUES(`sort_no`);


-- =====================================================================
-- 3. 音色配置（F5-5）
-- =====================================================================
INSERT INTO `tts_voice`
  (`id`, `voice_code`, `voice_name`, `gender`, `vendor`, `vendor_voice_id`, `is_vip_only`, `sort_no`, `enabled`)
VALUES
  (1, 'female_warm',  '温柔女声', 'female', 'TBD', 'TBD_FEMALE_01', 0, 1, 1),
  (2, 'male_prof',    '沉稳男声', 'male',   'TBD', 'TBD_MALE_01',   0, 2, 1),
  (3, 'female_crisp', '干练女声', 'female', 'TBD', 'TBD_FEMALE_02', 1, 3, 1),
  (4, 'male_youth',   '青年男声', 'male',   'TBD', 'TBD_MALE_02',   1, 4, 1)
ON DUPLICATE KEY UPDATE
  `voice_name` = VALUES(`voice_name`),
  `is_vip_only` = VALUES(`is_vip_only`),
  `sort_no`    = VALUES(`sort_no`);


-- =====================================================================
-- 4. 会员套餐（F13-1）价格为占位，需按最终定价替换
-- =====================================================================
INSERT INTO `membership_plan`
  (`id`, `plan_code`, `plan_name`, `duration_days`, `price`, `origin_price`, `discount_note`, `sort_no`, `on_sale`)
VALUES
  (1, 'monthly',   '连续包月', 30,  39.00,  59.00, '首月立减20元', 3, 1),
  (2, 'quarterly', '季度卡',   90,  99.00, 177.00, '相当于33元/月', 2, 1),
  (3, 'yearly',    '年度卡',   365, 299.00, 708.00, '相当于25元/月，最超值', 1, 1)
ON DUPLICATE KEY UPDATE
  `plan_name`     = VALUES(`plan_name`),
  `price`         = VALUES(`price`),
  `origin_price`  = VALUES(`origin_price`),
  `discount_note` = VALUES(`discount_note`),
  `sort_no`       = VALUES(`sort_no`);


-- =====================================================================
-- 5. 数据字典
-- =====================================================================
INSERT INTO `sys_dict` (`id`, `dict_code`, `dict_name`, `description`) VALUES
  (1, 'difficulty',      '面试难度',     '面试难度等级'),
  (2, 'interview_stage', '面试阶段',     '五阶段结构化面试的阶段编码'),
  (3, 'annotation_type', '回放标注类型', '逐题回放中的问题标注类型'),
  (4, 'job_status',      '求职状态',     '用户当前求职阶段'),
  (5, 'question_type',   '题型',         '题库题目类型'),
  (6, 'match_status',    '岗位匹配状态', '简历/能力与岗位要求的匹配结果'),
  (7, 'action_type',     '改进行动类型', '改进建议对应的行动分类')
ON DUPLICATE KEY UPDATE `dict_name` = VALUES(`dict_name`);

INSERT INTO `sys_dict_item` (`dict_code`, `item_value`, `item_label`, `sort_no`, `enabled`) VALUES
  ('difficulty', 'junior', '初级（校园/实习）', 1, 1),
  ('difficulty', 'middle', '中级（1-3年）',    2, 1),
  ('difficulty', 'senior', '高级（3年以上）',  3, 1),

  ('interview_stage', 'P1', '开场与自我介绍', 1, 1),
  ('interview_stage', 'P2', '简历深挖',       2, 1),
  ('interview_stage', 'P3', '专业能力',       3, 1),
  ('interview_stage', 'P4', '行为面试',       4, 1),
  ('interview_stage', 'P5', '反向提问',       5, 1),

  ('annotation_type', 'long_pause',   '长时间停顿',   1, 1),
  ('annotation_type', 'filler',       '口头禅密集',   2, 1),
  ('annotation_type', 'off_topic',    '跑题',         3, 1),
  ('annotation_type', 'no_detail',    '缺乏具体细节', 4, 1),
  ('annotation_type', 'no_data',      '缺少量化结果', 5, 1),
  ('annotation_type', 'unclear_role', '个人角色不清', 6, 1),
  ('annotation_type', 'highlight',    '高光时刻',     7, 1),

  ('job_status', 'student', '在校生',   1, 1),
  ('job_status', 'intern',  '找实习',   2, 1),
  ('job_status', 'seeking', '社招跳槽', 3, 1),

  ('question_type', 'self_intro',   '自我介绍', 1, 1),
  ('question_type', 'professional', '专业题',   2, 1),
  ('question_type', 'behavior',     '行为题',   3, 1),
  ('question_type', 'scenario',     '情景题',   4, 1),
  ('question_type', 'pressure',     '压力题',   5, 1),

  ('match_status', 'matched', '已具备',   1, 1),
  ('match_status', 'partial', '部分具备', 2, 1),
  ('match_status', 'missing', '缺失',     3, 1),

  ('action_type', 'practice',   '专项练习', 1, 1),
  ('action_type', 'learn',      '学习资料', 2, 1),
  ('action_type', 'fix_resume', '修改简历', 3, 1);


-- =====================================================================
-- 6. 管理员账号
--    默认账号 admin / admin123（下方为 admin123 的真实 bcrypt 哈希，部署前请修改密码）
--    生成方式：python -c "from passlib.context import CryptContext; print(CryptContext(schemes=['bcrypt']).hash('你的密码'))"
-- =====================================================================
INSERT INTO `admin_user` (`id`, `username`, `password_hash`, `real_name`, `role`, `status`)
VALUES (1, 'admin', '$2b$12$bnsYhICY0ILVClU2tJDUVurMTk2KeN1Di62.umEBGX/XCpvxuH/gO', '系统管理员', 'super', 1)
ON DUPLICATE KEY UPDATE `real_name` = VALUES(`real_name`);


-- =====================================================================
-- 7. 提示词初始版本（F15-5，支持版本管理与灰度）
--    内容为骨架示例，需由算法同学补充完整后上线
-- =====================================================================
INSERT INTO `prompt_config` (`id`, `prompt_key`, `version`, `title`, `content`, `gray_ratio`, `status`, `remark`) VALUES
  (1, 'question_gen', 'v1.0', '题目生成-基础版',
   '你是AI面试官。请基于候选人的简历经历与目标岗位JD，围绕指定的【考察点】生成一道面试问题。\n要求：\n1. 问题必须紧扣考察点，且换作真实面试官也会这样问；\n2. 单题口语长度不超过60字，适合语音播报；\n3. 不得与已提问过的内容重复；\n4. 直接输出问题本身，不要输出任何解释或前缀。',
   100, 1, '初始版本'),
  (2, 'follow_up', 'v1.0', '追问决策-基础版',
   '你是AI面试官。请判断对候选人的回答是否需要追问。\n【追问触发条件】\n- 回答时长<15秒或过于概括 → 追问具体例子\n- 缺少量化结果 → 追问数据\n- 只讲团队成果未说明个人贡献 → 追问个人角色\n- 回答已包含情境-任务-行动-结果 → 不再追问\n- 该题已追问2次 → 强制结束\n请以JSON输出：{"action":"follow_up|next_question|next_stage","question":"追问或下一题内容","reason":"决策理由"}',
   100, 1, '初始版本'),
  (3, 'scoring', 'v1.0', '评分Rubric-基础版',
   '你是资深面试评估专家。请依据Rubric对候选人的单题回答评分。\n【评分原则】\n1. 每条扣分必须引用候选人原话或标注具体时间段作为证据，禁止无依据的主观评价；\n2. 按0-100分打分，60分为及格基准；\n3. 输出JSON：{"score":85,"hit_point":"答到的点","miss_point":"未答到的点","comment":"点评"}',
   100, 1, '初始版本'),
  (4, 'reference', 'v1.0', '优化范例生成-基础版',
   '你是面试辅导专家。请针对候选人的原回答，给出一版优化示范。\n要求：\n1. 保留候选人的真实经历，不编造事实；\n2. 按STAR结构重组，补充缺失的量化结果或个人贡献提示（用【请补充：具体数字】标注，不要替用户编数据）；\n3. 说明改动点及原因。',
   100, 1, '初始版本'),
  (5, 'resume_parse', 'v1.0', '简历解析-基础版',
   '请从简历文本中抽取结构化信息，输出JSON：{"education":[],"experience":[],"project":[],"skill":[],"award":[]}。\n要求：忠实原文，不推断不编造；无法识别的字段留空字符串；日期统一为YYYY-MM格式。',
   100, 1, '初始版本'),
  (6, 'diagnose', 'v1.0', '简历诊断-基础版',
   '你是资深招聘官。请诊断这份简历的问题。\n重点检查：缺少量化结果、职责描述无动作动词、经历与目标岗位无关、表述冗长、关键技能缺失。\n输出JSON数组，每项含：section_type、issue_type、severity、original_text、problem_desc、suggestion、rewritten_text。',
   100, 1, '初始版本')
ON DUPLICATE KEY UPDATE `content` = VALUES(`content`), `status` = VALUES(`status`);


-- =====================================================================
-- 8. 题库种子数据（同时作为LLM故障时的兜底题源，F6-7）
-- =====================================================================
INSERT INTO `question_bank`
  (`job_title`, `industry`, `stage`, `question_type`, `difficulty`, `content`, `exam_point`, `answer_hint`, `tags`, `status`)
VALUES
  ('通用', NULL, 'P1', 'self_intro', 'junior',
   '请用一到两分钟做一个自我介绍，重点说明你为什么适合这个岗位。',
   '表达结构、自我认知、时间控制',
   '建议采用"我是谁-我做过什么-我为什么来"三段式，避免复述简历。控制在90秒内。',
   '自我介绍,通用', 1),
  ('通用', NULL, 'P4', 'behavior', 'middle',
   '请讲一个你在团队中与他人产生意见分歧的经历，你是怎么处理的？',
   '冲突处理、沟通协作、STAR完整度',
   '需说清分歧内容、你的判断依据、采取的具体行动、最终结果和你的反思。',
   '行为面试,团队协作', 1),
  ('通用', NULL, 'P4', 'behavior', 'middle',
   '描述一次你必须在很短时间内交付、且资源明显不足的经历。',
   '抗压能力、优先级判断、资源协调',
   '重点讲取舍逻辑：砍掉了什么、为什么砍、结果如何。',
   '行为面试,抗压', 1),
  ('通用', NULL, 'P4', 'behavior', 'senior',
   '讲一个你主导推动、但最终失败的项目，你从中学到了什么？',
   '复盘能力、责任感、成长性',
   '要敢于承认自己的判断失误，并说明后续如何改进了工作方式。',
   '行为面试,复盘', 1),
  ('通用', NULL, 'P3', 'pressure', 'senior',
   '如果我现在告诉你，你刚才的回答完全没有说服力，你会怎么回应？',
   '情绪稳定性、临场反应',
   '保持冷静，不辩解，先确认对方的具体疑虑，再有针对性地补充证据。',
   '压力面试,应变', 1),
  ('前端工程师', '互联网', 'P3', 'professional', 'middle',
   '请说明浏览器从输入URL到页面渲染完成，中间经历了哪些关键步骤。',
   '基础知识深度、表达条理性',
   '按 DNS → TCP → HTTP请求 → 解析构建DOM/CSSOM → 布局 → 绘制 的顺序讲，可补充重排重绘。',
   '前端,浏览器原理', 1),
  ('后端工程师', '互联网', 'P3', 'professional', 'middle',
   '你的服务突然出现大量超时，请描述你的排查思路。',
   '问题定位能力、系统性思维',
   '从监控指标入手，逐层排查：网络 → 机器负载 → 数据库慢查询 → 代码逻辑 → 依赖服务。',
   '后端,故障排查', 1),
  ('产品经理', '互联网', 'P3', 'professional', 'middle',
   '如果让你砍掉产品的一个核心功能，你会怎么决策？',
   '数据分析能力、取舍判断、用户洞察',
   '需说明决策依据（使用率、商业价值、维护成本）以及如何处理受影响用户。',
   '产品,需求取舍', 1),
  ('数据分析师', '互联网', 'P3', 'professional', 'middle',
   '某指标本周环比下跌15%，你会如何分析原因？',
   '结构化分析、归因能力',
   '先确认数据准确性，再做维度拆解（时间/渠道/人群），最后定位到具体环节并验证。',
   '数据分析,归因', 1)
ON DUPLICATE KEY UPDATE `content` = VALUES(`content`);


-- =====================================================================
-- 9. 面试技巧知识库种子数据（F12-3）
-- =====================================================================
INSERT INTO `knowledge_article`
  (`title`, `category`, `dimension_code`, `summary`, `content`, `tags`, `read_minutes`, `sort_no`, `status`, `published_at`)
VALUES
  ('STAR法则：把经历讲得像一个故事', 'star', 'experience_evidence',
   '用情境-任务-行动-结果四步结构，让你的回答有细节、有说服力。',
   'STAR是行为面试最通用的表达结构：\n\nS（Situation 情境）：交代背景，一句话说清当时的处境。\nT（Task 任务）：你被赋予的目标是什么，难点在哪。\nA（Action 行动）：**重点部分**，你具体做了什么，注意用"我"而不是"我们"。\nR（Result 结果）：量化结果，如"转化率提升12%"、"耗时从3天缩短到4小时"。\n\n常见错误：A部分说得太笼统（"我负责沟通协调"），R部分没有数字。面试官追问的绝大多数情况，都是因为你跳过了A和R。',
   'STAR,行为面试,表达', 5, 1, 1, NOW(3)),
  ('自我介绍的黄金90秒', 'self_intro', 'logic_clarity',
   '不要复述简历，用"我是谁-我做过什么-我为什么来"三段式。',
   '好的自我介绍时长控制在90秒左右，结构如下：\n\n1. 我是谁（10秒）：姓名 + 当前身份 + 一个标签化的定位。\n2. 我做过什么（50秒）：只讲1-2个与目标岗位**最相关**的经历，用STAR简述，一定要带数字。\n3. 我为什么来（30秒）：说明你对这个岗位/公司的具体兴趣点，而不是"贵司平台大"。\n\n避坑：不要按时间线流水账式复述简历；不要说"我学习能力强"这种无证据的自我评价。',
   '自我介绍,开场', 4, 2, 1, NOW(3)),
  ('被追问到答不上来时怎么办', 'pressure', 'resilience',
   '卡壳不是减分项，胡编和沉默才是。三个可执行的应对话术。',
   '被追问到不会，面试官考察的往往是你的诚实度与应变，而不是你是否全知。\n\n应对方式：\n1. **诚实承认 + 说明思路**："这块我没有直接实践过，如果要解决，我会先……"\n2. **请求澄清**："您指的是A场景还是B场景？我想确认一下再回答。"——这能争取思考时间，也显得严谨。\n3. **迁移到已知领域**："这个我没做过，但我处理过一个类似的问题……"\n\n绝对避免：不懂装懂编造细节。有经验的面试官两三个追问就能戳穿，这比承认不会严重得多。',
   '压力面试,应变,话术', 4, 3, 1, NOW(3)),
  ('口头禅与停顿：怎么把话说话利索', 'star', 'speech_delivery',
   '语速、停顿、填充词是可以在一周内显著改善的技术问题。',
   '语音面试会暴露你平时注意不到的表达问题，主要有三类：\n\n1. **填充词过多**（"嗯""那个""就是说""然后"）：成因是思考速度跟不上说话速度。对策是——允许自己停顿，用沉默代替填充词。2秒的沉默听起来是"在思考"，连续5个"嗯"听起来是"没准备好"。\n2. **语速过快**：紧张时语速会不自觉加快。目标语速为 200-240 字/分钟。\n3. **回答过长**：单题作答控制在 60-120 秒。超过 2 分钟面试官注意力会下降。\n\n练习方法：录一段自己的回答回听，数一下填充词出现的次数，通常会远超你的预期。',
   '语音表达,口头禅,语速', 6, 4, 1, NOW(3)),
  ('简历里最容易被追问的三个坑', 'resume', 'experience_evidence',
   '写上去的每一句话，都要准备好被追问三层。',
   '面试官的深挖几乎总是从以下三个点切入：\n\n1. **没有数字的成果**：写了"显著提升了性能"，一定会被问"提升了多少"。写不出来就别写形容词，去找真实数据。\n2. **只讲团队不讲个人**：写了"我们完成了XX系统"，一定会被问"你具体负责哪一块"。准备时要分清"我做的"和"我参与的"。\n3. **项目描述没有难点**：只写"使用了某技术栈"，会被问"为什么选它，遇到什么问题"。每个项目准备一个真实的技术权衡或踩坑故事。\n\n自检方法：对着简历每一行问自己"如果我是面试官，我会追问什么"，答不上来的就删掉或改掉。',
   '简历,追问,准备', 5, 5, 1, NOW(3))
ON DUPLICATE KEY UPDATE `summary` = VALUES(`summary`);


-- =====================================================================
-- 10. 面经种子数据（示例）
-- =====================================================================
INSERT INTO `experience_post`
  (`title`, `company_name`, `job_title`, `industry`, `summary`, `content`, `tags`, `status`, `published_at`)
VALUES
  ('某大厂后端一面：项目深挖了整整25分钟', '示例公司', '后端工程师', '互联网',
   '整场45分钟，自我介绍后几乎所有时间都在深挖简历上的项目。',
   '面试官上来先让自我介绍，然后直接进入简历深挖，围绕我写的一个"高并发订单系统"连续追问了25分钟：\n\n1. QPS 峰值多少？这个数字是怎么测出来的？\n2. 用了什么限流方案？为什么不用令牌桶？\n3. 缓存穿透怎么解决的？如果缓存和数据库同时挂了怎么办？\n4. 你说"性能提升了3倍"，对比基线是什么？\n\n体会：简历上每一个数字都必须经得起追问，我事先没准备基线的说法，第4问答得很被动。建议大家写简历时给每个数字都准备好"这个数怎么来的"。',
   '后端,一面,项目深挖', 1, NOW(3))
ON DUPLICATE KEY UPDATE `summary` = VALUES(`summary`);


-- =====================================================================
-- 初始化完成校验语句（可选执行）
-- =====================================================================
-- SELECT
--   (SELECT COUNT(*) FROM `eval_dimension`)                          AS 评分维度,
--   (SELECT SUM(`weight`) FROM `eval_dimension` WHERE `enabled`=1)   AS 权重合计,
--   (SELECT COUNT(*) FROM `interview_persona`)                       AS 面试官人设,
--   (SELECT COUNT(*) FROM `tts_voice`)                               AS 音色数,
--   (SELECT COUNT(*) FROM `membership_plan`)                         AS 套餐数,
--   (SELECT COUNT(*) FROM `sys_dict_item`)                           AS 字典项,
--   (SELECT COUNT(*) FROM `question_bank`)                           AS 题库数,
--   (SELECT COUNT(*) FROM `knowledge_article`)                       AS 知识文章;
