-- =====================================================================
-- 端到端冒烟测试
-- 目的：验证表结构能真实支撑「注册 → 上传简历 → 语音面试 → 评估报告 → 成长档案」主链路
-- 安全：整体包在事务中执行并以 ROLLBACK 结束，不会留下任何测试数据
-- 执行：mysql -u root -p ai_interview < test_flow.sql
-- 预期：全部步骤输出 OK，且最终验证查询能正确返回结果
-- =====================================================================

USE `ai_interview`;
SET NAMES utf8mb4;

START TRANSACTION;

-- ---------- 步骤 1：注册用户（F1） ----------
INSERT INTO `user`
  (`id`, `phone_hash`, `nickname`, `role`, `status`, `job_status`, `register_channel`)
VALUES
  (900001, 'hash_demo_phone_001', '测试用户', 'free', 1, 'student', 'phone');

INSERT INTO `usage_quota` (`user_id`, `free_total`, `free_used`, `is_vip`)
VALUES (900001, 3, 0, 0);

INSERT INTO `user_consent` (`user_id`, `consent_type`, `granted`, `policy_ver`)
VALUES (900001, 'recording', 1, 'v1.0'),
       (900001, 'resume_process', 1, 'v1.0');

SELECT '步骤1 用户注册与授权' AS 步骤, COUNT(*) AS 结果 FROM `user` WHERE `id` = 900001;


-- ---------- 步骤 2：上传简历并解析（F2） ----------
INSERT INTO `resume`
  (`id`, `user_id`, `resume_name`, `file_url`, `file_type`, `parse_status`, `is_default`)
VALUES
  (910001, 900001, '前端工程师简历', 'oss://resume/demo/910001.pdf', 'pdf', 2, 1);

INSERT INTO `resume_project`
  (`id`, `resume_id`, `project_name`, `role_name`, `tech_stack`, `description`, `my_contribution`, `result_metric`)
VALUES
  (920001, 910001, '校园二手交易平台', '前端负责人',
   'React,TypeScript,Vite',
   '面向校内学生的二手交易平台，日活约2000',
   '独立负责前端架构搭建与性能优化，主导首屏加载优化',
   '首屏加载从3.2s降至1.1s');

INSERT INTO `resume_experience`
  (`id`, `resume_id`, `company_name`, `position_name`, `is_internship`, `description`)
VALUES
  (921001, 910001, '某互联网公司', '前端开发实习生', 1,
   '参与B端管理后台开发，负责3个业务模块的前端实现');

INSERT INTO `resume_skill` (`resume_id`, `skill_name`, `proficiency`, `category`)
VALUES (910001, 'React', '熟练', '框架'),
       (910001, 'TypeScript', '熟悉', '语言'),
       (910001, '性能优化', '了解', '工具');

SELECT '步骤2 简历解析' AS 步骤,
       (SELECT COUNT(*) FROM `resume_project` WHERE `resume_id` = 910001) AS 项目数,
       (SELECT COUNT(*) FROM `resume_skill`  WHERE `resume_id` = 910001) AS 技能数;


-- ---------- 步骤 3：填写目标岗位（F3） ----------
INSERT INTO `job_target`
  (`id`, `user_id`, `job_title`, `industry`, `city`, `jd_raw`, `source`)
VALUES
  (930001, 900001, '前端工程师', '互联网', '北京',
   '负责Web前端开发，要求熟悉React、TypeScript，具备性能优化经验，有大型项目经验者优先', 'manual');

INSERT INTO `job_skill_requirement` (`job_target_id`, `require_name`, `require_type`, `importance`, `sort_no`)
VALUES (930001, 'React',       'skill', 3, 1),
       (930001, 'TypeScript',  'skill', 3, 2),
       (930001, '性能优化',     'skill', 2, 3),
       (930001, '大型项目经验', 'experience', 2, 4);

SELECT '步骤3 岗位JD解析' AS 步骤, COUNT(*) AS 要求项 FROM `job_skill_requirement` WHERE `job_target_id` = 930001;


-- ---------- 步骤 4：创建面试场次 + 预生成考察点清单（F6-1） ----------
INSERT INTO `interview_session`
  (`id`, `session_no`, `user_id`, `resume_id`, `job_target_id`, `persona_code`, `difficulty`, `voice_code`, `status`, `current_stage`, `plan_question_count`)
VALUES
  (940001, 'SE20260901000001', 900001, 910001, 930001, 'guide', 'junior', 'female_warm', 1, 'P1', 4);

INSERT INTO `interview_plan_point` (`session_id`, `stage`, `seq`, `point_name`, `source`, `ref_type`, `ref_id`, `status`)
VALUES (940001, 'P1', 1, '表达结构与自我认知',        'general', NULL,        NULL,   0),
       (940001, 'P2', 1, '校园二手交易平台-技术选型',   'resume',  'project',   920001, 0),
       (940001, 'P2', 2, '校园二手交易平台-个人贡献',   'resume',  'project',   920001, 0),
       (940001, 'P3', 1, 'React 掌握程度',             'jd',      'requirement', 1,    0);

INSERT INTO `interview_stage_progress` (`session_id`, `stage`, `stage_name`, `planned_count`, `status`)
VALUES (940001, 'P1', '开场与自我介绍', 1, 1),
       (940001, 'P2', '简历深挖',       2, 0),
       (940001, 'P3', '专业能力',       1, 0);

SELECT '步骤4 开面与考察点预生成' AS 步骤, COUNT(*) AS 考察点数 FROM `interview_plan_point` WHERE `session_id` = 940001;


-- ---------- 步骤 5：提问与作答（P1 一题 + P2 首问 + P2 追问） ----------
INSERT INTO `interview_question`
  (`id`, `session_id`, `stage`, `seq`, `stage_seq`, `parent_question_id`, `round_no`, `content`, `exam_point`, `plan_point_id`, `source`)
VALUES
  (950001, 940001, 'P1', 1, 1, NULL,   1, '请用一到两分钟做一个自我介绍。',                '表达结构与自我认知',       1, 'ai'),
  (950002, 940001, 'P2', 2, 1, NULL,   1, '我看到你做过校园二手交易平台，讲讲这个项目。',  '项目整体理解',             2, 'ai'),
  (950003, 940001, 'P2', 3, 2, 950002, 2, '你说首屏从3.2秒降到1.1秒，具体做了哪些优化？',  '技术细节与量化结果真实性', 3, 'ai');

-- P1 作答
INSERT INTO `interview_answer`
  (`id`, `session_id`, `question_id`, `user_id`, `input_mode`, `audio_url`, `audio_expire_at`,
   `transcript`, `status`, `duration_ms`, `first_response_ms`, `word_count`,
   `speech_rate`, `pause_count`, `max_pause_ms`, `filler_word_count`)
VALUES
  (960001, 940001, 950001, 900001, 'voice', 'oss://audio/940001/950001.opus', DATE_ADD(NOW(3), INTERVAL 90 DAY),
   '面试官您好，我是XX大学计算机专业的大四学生，主修前端方向。我做过一个校园二手交易平台，负责前端架构，把首屏加载优化到了1.1秒。我对贵司的前端工程化方向很感兴趣。',
   1, 78000, 2100, 96, 214.50, 4, 1800, 6);

-- P2 首问作答（缺乏细节，触发追问）
INSERT INTO `interview_answer`
  (`id`, `session_id`, `question_id`, `user_id`, `input_mode`, `audio_url`, `audio_expire_at`,
   `transcript`, `status`, `duration_ms`, `first_response_ms`, `word_count`,
   `speech_rate`, `pause_count`, `max_pause_ms`, `filler_word_count`)
VALUES
  (960002, 940001, 950002, 900001, 'voice', 'oss://audio/940001/950002.opus', DATE_ADD(NOW(3), INTERVAL 90 DAY),
   '嗯，这个项目就是那个，主要是做了一个二手交易平台，用了React和TypeScript，然后就是，我们团队一起做的，效果还不错，性能也优化了一些。',
   1, 22000, 3500, 62, 169.00, 7, 2600, 11);

-- P2 追问作答（有细节，表现更好）
INSERT INTO `interview_answer`
  (`id`, `session_id`, `question_id`, `user_id`, `input_mode`, `audio_url`, `audio_expire_at`,
   `transcript`, `status`, `duration_ms`, `first_response_ms`, `word_count`,
   `speech_rate`, `pause_count`, `max_pause_ms`, `filler_word_count`)
VALUES
  (960003, 940001, 950003, 900001, 'voice', 'oss://audio/940001/950003.opus', DATE_ADD(NOW(3), INTERVAL 90 DAY),
   '主要做了三件事。第一是路由级别的懒加载，把首屏不需要的模块拆出去，包体积从1.8M降到600K。第二是图片改成WebP格式并加了懒加载。第三是把首屏数据请求做了接口合并，从5个请求减到2个。最终首屏时间从3.2秒降到1.1秒，用Lighthouse测的。',
   1, 95000, 1800, 138, 232.00, 2, 900, 2);

-- 填充词明细（支撑回放标注精确定位）
INSERT INTO `answer_filler_word` (`answer_id`, `word`, `hit_count`, `positions`)
VALUES (960002, '嗯',    4, CAST('[1200, 5600, 11200, 18400]' AS JSON)),
       (960002, '那个',  3, CAST('[3400, 9800, 15600]' AS JSON)),
       (960002, '然后',  2, CAST('[7200, 14300]' AS JSON)),
       (960002, '就是',  2, CAST('[4200, 16800]' AS JSON));

-- 回放标注（每条都必须能定位到具体片段）
INSERT INTO `answer_annotation` (`answer_id`, `session_id`, `start_ms`, `end_ms`, `annot_type`, `polarity`, `severity`, `excerpt`, `comment`)
VALUES (960002, 940001,  9800, 12600, 'long_pause', 2, 3, NULL, '此处停顿2.6秒，明显卡壳，说明对项目的整体描述没有预先组织'),
       (960002, 940001,  1200, 18400, 'filler',     2, 3, NULL, '本段共出现11次填充词（嗯4次、那个3次、然后2次、就是2次），建议用停顿替代填充词'),
       (960002, 940001, 15000, 20000, 'unclear_role', 2, 2, '我们团队一起做的', '使用了"我们"，未说明个人具体负责哪一块，面试官无法判断你的贡献'),
       (960002, 940001, 20000, 22000, 'no_data',    2, 3, '效果还不错，性能也优化了一些', '用"还不错""一些"这类模糊表述，没有任何量化数据'),
       (960003, 940001, 10000, 95000, 'highlight',  1, 1, '第一是路由级别的懒加载…用Lighthouse测的', '回答结构清晰（分三点）、有量化数据、说明了测量方法，是本场最佳回答');

SELECT '步骤5 提问作答与标注' AS 步骤,
       (SELECT COUNT(*) FROM `interview_question`    WHERE `session_id` = 940001) AS 题目数,
       (SELECT COUNT(*) FROM `interview_answer`      WHERE `session_id` = 940001) AS 作答数,
       (SELECT COUNT(*) FROM `answer_annotation`     WHERE `session_id` = 940001) AS 标注数;


-- ---------- 步骤 6：生成评估报告（F9） ----------
INSERT INTO `evaluation_report`
  (`id`, `report_no`, `session_id`, `user_id`, `job_target_id`, `total_score`, `grade`, `match_rate`,
   `summary`, `strength_note`, `weakness_note`, `status`, `generated_at`)
VALUES
  (970001, 'RP20260901000001', 940001, 900001, 930001, 73.25, 'B', 68.00,
   '技术能力扎实，被追问后能给出结构清晰、有数据支撑的回答；但初始表达过于笼统，需要主动展开细节而不是等面试官追问。',
   '被追问时能迅速组织出"三点式"结构并附带具体数据，说明准备充分、技术理解到位。',
   '第一轮回答习惯用"我们""还不错"这类模糊表述，需要被追问才展开，会显著拉低面试官的第一印象。',
   2, NOW(3));

-- 六维得分（加权总分 = 78*30% + 72*20% + 80*20% + 58*15% + 75*10% + 65*5% = 73.25）
INSERT INTO `report_dimension_score`
  (`report_id`, `dimension_code`, `dimension_name`, `score`, `weight`, `weighted_score`, `evidence`)
VALUES
  (970001, 'professional_depth',  '专业深度与岗位匹配度', 78.00, 30.00, 23.40, '追问环节准确说出懒加载、WebP、接口合并三种优化手段，技术判断正确'),
  (970001, 'experience_evidence', '经历真实性与细节支撑', 72.00, 20.00, 14.40, '首轮回答无具体细节（00:15"我们团队一起做的"），追问后补充了完整数据'),
  (970001, 'logic_clarity',       '逻辑结构与表达清晰度', 80.00, 20.00, 16.00, '追问回答采用"第一/第二/第三"结构，层次清晰'),
  (970001, 'speech_delivery',     '沟通表达与语音表现',   58.00, 15.00,  8.70, '首轮出现11次填充词、2.6秒长停顿，语速169字/分钟偏慢'),
  (970001, 'resilience',          '应变与抗压能力',       75.00, 10.00,  7.50, '被追问后回答质量大幅提升，说明具备临场调整能力'),
  (970001, 'professionalism',     '职业素养与反问质量',   65.00,  5.00,  3.25, '未进入反向提问环节，按基准分计');

-- 逐题点评
INSERT INTO `report_question_review`
  (`report_id`, `question_id`, `stage`, `score`, `hit_point`, `miss_point`, `comment`, `is_highlight`)
VALUES
  (970001, 950001, 'P1', 75.00, '说明了专业方向与目标岗位的一致性', '未说明自己为什么胜任', '结构完整、时间控制合理，但"我很感兴趣"缺乏支撑，建议补一个具体的匹配点', 0),
  (970001, 950002, 'P2', 52.00, '提到了技术栈', '没有个人角色、没有量化结果、细节缺失', '回答过于概括，连续使用"我们""还不错""一些"，需要被追问才能展开，是本场最大失分项', 0),
  (970001, 950003, 'P2', 91.00, '三点式结构清晰，每点都有具体数据，说明了测量方法', '未提及优化过程中的取舍', '本场最佳回答。分三点、有数据、有工具，回答质量与首轮形成鲜明对比', 1);

-- AI 优化范例
INSERT INTO `answer_reference`
  (`id`, `answer_id`, `report_id`, `original_excerpt`, `optimized_answer`, `explanation`, `is_vip_only`)
VALUES
  (980001, 960002, 970001,
   '我们团队一起做的，效果还不错，性能也优化了一些',
   '这个平台我独立负责前端架构。技术上用 React 做组件化、TypeScript 保证类型安全，并针对首屏做了三件事：一是路由级懒加载，包体积从1.8M降到600K；二是图片转WebP并懒加载；三是首屏接口从5个合并到2个。最终首屏从3.2秒降到1.1秒，用Lighthouse实测。',
   '改了三点：1）把"我们"换成"我独立负责"，明确个人角色；2）把"还不错""一些"替换为可验证的数字；3）直接给出面试官必然会追问的细节，避免被动。注意：【请补充：具体数字】需替换为你项目的真实数据，不要照抄。',
   0);

-- 岗位匹配度明细
INSERT INTO `report_match_item` (`report_id`, `require_name`, `require_type`, `match_status`, `importance`, `evidence`, `advice`, `sort_no`)
VALUES (970001, 'React',       'skill',      'matched', 3, '项目中明确使用React做组件化开发', NULL, 1),
       (970001, 'TypeScript',  'skill',      'matched', 3, '项目中明确使用TypeScript', NULL, 2),
       (970001, '性能优化',     'skill',      'partial', 2, '有首屏优化实践，但对指标体系和工具链的描述不够系统', '补充性能指标体系（FCP/LCP/CLS）与监控方案的理解', 3),
       (970001, '大型项目经验', 'experience', 'missing', 2, '仅有校内项目，无大型工程经验', '在简历中补充项目的复杂度说明（并发量、代码规模、协作人数）', 4);

-- 改进建议
INSERT INTO `report_suggestion` (`report_id`, `seq`, `dimension_code`, `title`, `content`, `priority`, `action_type`, `action_ref_id`)
VALUES (970001, 1, 'experience_evidence', '把首轮回答就讲到"追问后"的水平',
        '你的追问回答质量远高于首轮。练习时把每一段经历都按STAR写成90秒版本，首轮就主动讲出细节和数据，不要等面试官追问。', 1, 'practice', NULL),
       (970001, 2, 'speech_delivery', '用停顿替代填充词',
        '本场共出现11次填充词。练习方法：录音回听并计数，说话时用2秒沉默代替"嗯""那个"，听感上会从"没准备好"变成"在思考"。', 1, 'learn', NULL),
       (970001, 3, 'professional_depth', '补齐性能优化的系统性理解',
        '你讲清了做了什么，但没讲清为什么这么做。建议补充Web Vitals指标体系与监控方案，这是该岗位的核心要求项。', 2, 'learn', NULL),
       (970001, 4, 'experience_evidence', '简历中补充项目复杂度的量化说明',
        '"校园二手交易平台"听起来规模偏小。补充日活、代码规模、协作人数等背景，可以显著提升经历的分量。', 2, 'fix_resume', NULL);

SELECT '步骤6 评估报告生成' AS 步骤,
       (SELECT COUNT(*) FROM `report_dimension_score` WHERE `report_id` = 970001) AS 维度数,
       (SELECT COUNT(*) FROM `report_question_review` WHERE `report_id` = 970001) AS 逐题点评,
       (SELECT COUNT(*) FROM `report_suggestion`      WHERE `report_id` = 970001) AS 改进建议;


-- ---------- 步骤 7：写入能力快照（F10） ----------
INSERT INTO `capability_snapshot`
  (`user_id`, `session_id`, `report_id`, `job_title`, `total_score`, `dimension_json`, `weakest_dim`, `snapshot_date`)
VALUES
  (900001, 940001, 970001, '前端工程师', 73.25,
   CAST('{"professional_depth":78.0,"experience_evidence":72.0,"logic_clarity":80.0,"speech_delivery":58.0,"resilience":75.0,"professionalism":65.0}' AS JSON),
   'speech_delivery', CURDATE());

SELECT '步骤7 能力快照归档' AS 步骤, COUNT(*) AS 快照数 FROM `capability_snapshot` WHERE `user_id` = 900001;


-- ---------- 步骤 8：校验核心业务查询 ----------

-- 8.1 加权总分是否等于各维度加权和（验证评分模型自洽）
SELECT
  '8.1 评分模型校验' AS 校验项,
  ROUND(SUM(`weighted_score`), 2) AS 维度加权和,
  (SELECT `total_score` FROM `evaluation_report` WHERE `id` = 970001) AS 报告总分,
  CASE WHEN ABS(SUM(`weighted_score`) - (SELECT `total_score` FROM `evaluation_report` WHERE `id` = 970001)) < 0.5
       THEN 'OK' ELSE 'MISMATCH' END AS 结论
FROM `report_dimension_score` WHERE `report_id` = 970001;

-- 8.2 六维雷达图数据查询
SELECT
  '8.2 雷达图数据' AS 校验项,
  d.`dimension_name` AS 维度,
  r.`score`          AS 得分,
  d.`weight`         AS 权重
FROM `report_dimension_score` r
JOIN `eval_dimension` d ON d.`dimension_code` = r.`dimension_code`
WHERE r.`report_id` = 970001
ORDER BY d.`sort_no`;

-- 8.3 逐题回放：题目 + 转写 + 标注（报告页核心查询）
SELECT
  '8.3 逐题回放' AS 校验项,
  q.`stage`                            AS 阶段,
  q.`seq`                              AS 题号,
  LEFT(q.`content`, 20)                AS 题干,
  a.`duration_ms` DIV 1000             AS 作答秒数,
  a.`filler_word_count`                AS 填充词,
  COUNT(an.`id`)                       AS 标注数
FROM `interview_question` q
LEFT JOIN `interview_answer`    a  ON a.`question_id` = q.`id`
LEFT JOIN `answer_annotation`   an ON an.`answer_id`  = a.`id`
WHERE q.`session_id` = 940001
GROUP BY q.`id`
ORDER BY q.`seq`;

-- 8.4 成长趋势：按时间拉取能力快照（成长档案页核心查询）
SELECT
  '8.4 成长趋势' AS 校验项,
  `snapshot_date`                                        AS 日期,
  `job_title`                                            AS 岗位,
  `total_score`                                          AS 总分,
  JSON_EXTRACT(`dimension_json`, '$.speech_delivery')    AS 语音表现
FROM `capability_snapshot`
WHERE `user_id` = 900001
ORDER BY `snapshot_date`;

-- 8.5 额度扣减与免费用户限额校验（发起面试前的校验查询）
SELECT
  '8.5 额度校验' AS 校验项,
  u.`role`                                        AS 角色,
  q.`free_total`                                  AS 免费总额,
  q.`free_used`                                   AS 已用,
  CASE WHEN u.`role` = 'vip' THEN '会员可直接面试'
       WHEN q.`free_used` < q.`free_total` THEN '免费额度充足，可发起'
       ELSE '额度已用尽，需订阅会员' END             AS 校验结果
FROM `usage_quota` q
JOIN `user` u ON u.`id` = q.`user_id`
WHERE q.`user_id` = 900001;

-- 8.6 音频 90 天清理扫描（定时任务 F14-3 使用）
SELECT
  '8.6 音频清理扫描' AS 校验项,
  COUNT(*) AS 待清理音频数
FROM `interview_answer`
WHERE `audio_purged` = 0
  AND `audio_expire_at` IS NOT NULL
  AND `audio_expire_at` < NOW(3);

-- ---------- 回滚，不留下任何测试数据 ----------
ROLLBACK;

SELECT '冒烟测试完成，事务已回滚，数据库中无残留测试数据' AS 最终结果;
