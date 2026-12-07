-- =====================================================================
-- 《模拟面试 AI 助手》 MySQL 数据库结构
-- 版本：V1.0
-- 对应文档：模拟面试AI助手_需求分析文档.md V1.0
-- 目标环境：MySQL 8.0（兼容 5.7，需支持 JSON 类型）
-- 字符集：utf8mb4 / utf8mb4_general_ci
-- 存储引擎：InnoDB
-- =====================================================================
-- 设计约定：
--   1. 所有业务表统一带 created_at / updated_at / deleted_at 审计字段；
--   2. deleted_at IS NULL 表示有效数据，软删除保留 7 天宽限期（对应 F14 合规模块）；
--   3. 金额统一 DECIMAL(10,2)，时间统一 DATETIME(3) 毫秒精度；
--   4. 枚举值含义见 sys_dict 字典表，状态机值在表注释中说明；
--   5. 外键用于表达实体关系，分库分表场景可在生产环境去除，由应用层保证。
-- =====================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS `ai_interview`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_general_ci;

USE `ai_interview`;


-- =====================================================================
-- 域 A：用户与账户（对应需求 F1）
-- =====================================================================

-- 用户主表
CREATE TABLE IF NOT EXISTS `user` (
  `id`               BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '用户ID',
  `phone`            VARCHAR(64)     DEFAULT NULL COMMENT '手机号（AES加密存储）',
  `phone_hash`       VARCHAR(64)     NOT NULL COMMENT '手机号HMAC哈希，用于唯一性校验与登录检索',
  `password_hash`    VARCHAR(128)    DEFAULT NULL COMMENT '密码哈希(bcrypt)，为空表示仅验证码登录',
  `nickname`         VARCHAR(50)     NOT NULL DEFAULT '' COMMENT '昵称',
  `avatar_url`       VARCHAR(500)    NOT NULL DEFAULT '' COMMENT '头像URL',
  `role`             VARCHAR(20)     NOT NULL DEFAULT 'free' COMMENT '角色：free-免费用户 vip-会员用户',
  `status`           TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-正常 2-封禁 3-注销中',
  `job_status`       VARCHAR(20)     DEFAULT NULL COMMENT '求职状态：student-在校 intern-实习 seeking-社招跳槽',
  `target_industry`  VARCHAR(50)     DEFAULT NULL COMMENT '目标行业',
  `birth_year`       SMALLINT        DEFAULT NULL COMMENT '出生年份，用于未成年人保护校验',
  `register_channel` VARCHAR(30)     NOT NULL DEFAULT 'phone' COMMENT '注册渠道：phone-手机号 wechat-微信',
  `last_login_at`    DATETIME(3)     DEFAULT NULL COMMENT '最近登录时间',
  `last_login_ip`    VARCHAR(64)     DEFAULT NULL COMMENT '最近登录IP',
  `created_at`       DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`       DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_at`       DATETIME(3)     DEFAULT NULL COMMENT '软删除时间（注销宽限期7天）',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_phone_hash` (`phone_hash`),
  KEY `idx_status_created` (`status`, `created_at`),
  KEY `idx_deleted_at` (`deleted_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='用户主表';


-- 第三方账号绑定表
CREATE TABLE IF NOT EXISTS `user_auth` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `user_id`     BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `auth_type`   VARCHAR(20)     NOT NULL COMMENT '授权类型：wechat-微信 qq-QQ',
  `open_id`     VARCHAR(128)    NOT NULL COMMENT '第三方开放ID',
  `union_id`    VARCHAR(128)    DEFAULT NULL COMMENT '第三方union_id',
  `nickname`    VARCHAR(100)    DEFAULT NULL COMMENT '第三方昵称快照',
  `avatar_url`  VARCHAR(500)    DEFAULT NULL COMMENT '第三方头像快照',
  `bind_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '绑定时间',
  `created_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_type_openid` (`auth_type`, `open_id`),
  KEY `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='第三方账号绑定表';


-- 短信验证码表（高频写入，可迁移至 Redis，此处保留用于对账与风控）
CREATE TABLE IF NOT EXISTS `sms_verify_code` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `phone_hash` VARCHAR(64)     NOT NULL COMMENT '手机号哈希',
  `biz_type`   VARCHAR(20)     NOT NULL DEFAULT 'login' COMMENT '业务类型：login-登录 register-注册 reset-重置',
  `code_hash`  VARCHAR(128)    NOT NULL COMMENT '验证码哈希，明文不落库',
  `ip`         VARCHAR(64)     DEFAULT NULL COMMENT '请求IP',
  `used`       TINYINT         NOT NULL DEFAULT 0 COMMENT '是否已使用：0-否 1-是',
  `expire_at`  DATETIME(3)     NOT NULL COMMENT '过期时间',
  `created_at` DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_phone_biz` (`phone_hash`, `biz_type`, `created_at`),
  KEY `idx_expire_at` (`expire_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='短信验证码表';


-- 用户授权记录表（合规留痕，对应 F14-1 明示授权）
CREATE TABLE IF NOT EXISTS `user_consent` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `user_id`     BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `consent_type` VARCHAR(30)    NOT NULL COMMENT '授权类型：recording-录音授权 resume_process-简历处理 auth_privacy-隐私协议',
  `granted`     TINYINT         NOT NULL DEFAULT 1 COMMENT '是否授权：0-撤回 1-已授权',
  `policy_ver`  VARCHAR(20)     NOT NULL DEFAULT '' COMMENT '授权时生效的协议版本号',
  `grant_ip`    VARCHAR(64)     DEFAULT NULL COMMENT '授权时IP',
  `grant_at`    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '授权时间',
  `revoke_at`   DATETIME(3)     DEFAULT NULL COMMENT '撤回时间',
  `created_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_type` (`user_id`, `consent_type`),
  KEY `idx_granted` (`granted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='用户授权记录表';


-- =====================================================================
-- 域 B：会员与订单（对应需求 F13）
-- =====================================================================

-- 会员套餐表
CREATE TABLE IF NOT EXISTS `membership_plan` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '套餐ID',
  `plan_code`    VARCHAR(30)     NOT NULL COMMENT '套餐编码：monthly-月卡 quarterly-季卡 yearly-年卡',
  `plan_name`    VARCHAR(50)     NOT NULL COMMENT '套餐名称',
  `duration_days` INT            NOT NULL COMMENT '权益天数',
  `price`        DECIMAL(10,2)   NOT NULL COMMENT '售价（元）',
  `origin_price` DECIMAL(10,2)   DEFAULT NULL COMMENT '原价（元）',
  `discount_note` VARCHAR(100)   DEFAULT NULL COMMENT '优惠文案',
  `sort_no`      INT             NOT NULL DEFAULT 0 COMMENT '排序号，越大越靠前',
  `on_sale`      TINYINT         NOT NULL DEFAULT 1 COMMENT '是否上架：0-下架 1-上架',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_plan_code` (`plan_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='会员套餐表';


-- 会员订阅表
CREATE TABLE IF NOT EXISTS `user_subscription` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '订阅ID',
  `user_id`    BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `plan_id`    BIGINT UNSIGNED NOT NULL COMMENT '套餐ID',
  `order_id`   BIGINT UNSIGNED DEFAULT NULL COMMENT '关联订单ID',
  `start_at`   DATETIME(3)     NOT NULL COMMENT '权益生效时间',
  `expire_at`  DATETIME(3)     NOT NULL COMMENT '权益到期时间',
  `status`     TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-生效中 2-已过期 3-已退款失效',
  `auto_renew` TINYINT         NOT NULL DEFAULT 0 COMMENT '是否自动续费：0-否 1-是',
  `created_at` DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at` DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_user_status` (`user_id`, `status`),
  KEY `idx_expire_at` (`expire_at`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='会员订阅表';


-- 用量额度表
CREATE TABLE IF NOT EXISTS `usage_quota` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `user_id`         BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `free_total`      INT             NOT NULL DEFAULT 3 COMMENT '免费额度总数（注册赠送3次）',
  `free_used`       INT             NOT NULL DEFAULT 0 COMMENT '已消耗免费额度',
  `vip_monthly_used` INT            NOT NULL DEFAULT 0 COMMENT '会员当月已面试次数',
  `stat_month`      CHAR(6)         NOT NULL DEFAULT '' COMMENT '统计月份YYYYMM，用于会员月度统计',
  `vip_expire_at`   DATETIME(3)     DEFAULT NULL COMMENT '会员到期时间（冗余，加速鉴权）',
  `is_vip`          TINYINT         NOT NULL DEFAULT 0 COMMENT '当前是否会员（冗余，0-否 1-是）',
  `created_at`      DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`      DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_id` (`user_id`),
  KEY `idx_vip_expire` (`is_vip`, `vip_expire_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='用量额度表';


-- 订单表（order 为保留字，故命名 order_info）
CREATE TABLE IF NOT EXISTS `order_info` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '订单ID',
  `order_no`      VARCHAR(64)     NOT NULL COMMENT '订单号（全局唯一，对外暴露）',
  `user_id`       BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `plan_id`       BIGINT UNSIGNED NOT NULL COMMENT '套餐ID',
  `order_type`    VARCHAR(20)     NOT NULL DEFAULT 'subscribe' COMMENT '订单类型：subscribe-订阅 renew-续费',
  `amount`        DECIMAL(10,2)   NOT NULL COMMENT '应付金额（元）',
  `pay_amount`    DECIMAL(10,2)   NOT NULL COMMENT '实付金额（元）',
  `pay_channel`   VARCHAR(20)     DEFAULT NULL COMMENT '支付渠道：wechat-微信 alipay-支付宝',
  `status`        TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-待支付 2-已支付 3-已关闭 4-已退款',
  `expire_at`     DATETIME(3)     NOT NULL COMMENT '订单关闭时间（未支付自动关单）',
  `paid_at`       DATETIME(3)     DEFAULT NULL COMMENT '支付完成时间',
  `refund_amount` DECIMAL(10,2)   NOT NULL DEFAULT 0.00 COMMENT '已退金额（元）',
  `refund_at`     DATETIME(3)     DEFAULT NULL COMMENT '退款时间',
  `client_ip`     VARCHAR(64)     DEFAULT NULL COMMENT '下单IP',
  `created_at`    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_order_no` (`order_no`),
  KEY `idx_user_status` (`user_id`, `status`, `created_at`),
  KEY `idx_expire_status` (`expire_at`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='订单表';


-- 支付流水表（记录第三方回调，用于对账与幂等）
CREATE TABLE IF NOT EXISTS `payment_record` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `order_id`       BIGINT UNSIGNED NOT NULL COMMENT '订单ID',
  `order_no`       VARCHAR(64)     NOT NULL COMMENT '订单号（冗余）',
  `transaction_no` VARCHAR(128)    DEFAULT NULL COMMENT '第三方交易流水号',
  `pay_channel`    VARCHAR(20)     NOT NULL COMMENT '支付渠道：wechat/alipay',
  `amount`         DECIMAL(10,2)   NOT NULL COMMENT '支付金额（元）',
  `notify_status`  TINYINT         NOT NULL DEFAULT 0 COMMENT '回调处理状态：0-未处理 1-成功 2-失败',
  `notify_raw`     JSON            DEFAULT NULL COMMENT '第三方回调原始报文',
  `notified_at`    DATETIME(3)     DEFAULT NULL COMMENT '回调时间',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_transaction` (`pay_channel`, `transaction_no`),
  KEY `idx_order_id` (`order_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='支付流水表';


-- =====================================================================
-- 域 C：简历与目标岗位（对应需求 F2 / F3 / F4）
-- =====================================================================

-- 简历主表
CREATE TABLE IF NOT EXISTS `resume` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '简历ID',
  `user_id`        BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `resume_name`    VARCHAR(100)    NOT NULL DEFAULT '我的简历' COMMENT '简历名称',
  `file_url`       VARCHAR(500)    NOT NULL DEFAULT '' COMMENT '原始文件对象存储URL（加密存储）',
  `file_type`      VARCHAR(20)     DEFAULT NULL COMMENT '文件类型：pdf/doc/docx/image',
  `file_size`      INT UNSIGNED    DEFAULT NULL COMMENT '文件大小（字节）',
  `parse_status`   TINYINT         NOT NULL DEFAULT 0 COMMENT '解析状态：0-待解析 1-解析中 2-成功 3-失败',
  `parse_fail_msg` VARCHAR(255)    DEFAULT NULL COMMENT '解析失败原因',
  `parsed_json`    JSON            DEFAULT NULL COMMENT '解析结果全量JSON（保留原始保真度）',
  `is_default`     TINYINT         NOT NULL DEFAULT 0 COMMENT '是否默认简历：0-否 1-是',
  `is_corrected`   TINYINT         NOT NULL DEFAULT 0 COMMENT '用户是否已人工校正：0-否 1-是',
  `word_count`     INT             DEFAULT NULL COMMENT '简历字数',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_at`     DATETIME(3)     DEFAULT NULL COMMENT '软删除时间（宽限期7天）',
  PRIMARY KEY (`id`),
  KEY `idx_user_deleted` (`user_id`, `deleted_at`, `created_at`),
  KEY `idx_parse_status` (`parse_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='简历主表';


-- 简历-教育经历
CREATE TABLE IF NOT EXISTS `resume_education` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `resume_id`   BIGINT UNSIGNED NOT NULL COMMENT '简历ID',
  `school_name` VARCHAR(200)    NOT NULL DEFAULT '' COMMENT '学校名称',
  `major_name`  VARCHAR(200)    DEFAULT NULL COMMENT '专业名称',
  `degree`      VARCHAR(30)     DEFAULT NULL COMMENT '学历：phd/master/bachelor/college/other',
  `start_date`  CHAR(7)         DEFAULT NULL COMMENT '开始时间YYYY-MM',
  `end_date`    CHAR(7)         DEFAULT NULL COMMENT '结束时间YYYY-MM，空表示至今',
  `gpa`         VARCHAR(30)     DEFAULT NULL COMMENT '绩点',
  `description` TEXT            COMMENT '在校经历描述',
  `sort_no`     INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_resume_id` (`resume_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='简历-教育经历';


-- 简历-工作/实习经历（简历深挖阶段的核心题源）
CREATE TABLE IF NOT EXISTS `resume_experience` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `resume_id`     BIGINT UNSIGNED NOT NULL COMMENT '简历ID',
  `company_name`  VARCHAR(200)    NOT NULL DEFAULT '' COMMENT '公司名称',
  `position_name` VARCHAR(200)    DEFAULT NULL COMMENT '职位名称',
  `industry`      VARCHAR(50)     DEFAULT NULL COMMENT '所属行业',
  `start_date`    CHAR(7)         DEFAULT NULL COMMENT '开始时间YYYY-MM',
  `end_date`      CHAR(7)         DEFAULT NULL COMMENT '结束时间YYYY-MM，空表示至今',
  `is_internship` TINYINT         NOT NULL DEFAULT 0 COMMENT '是否实习：0-否 1-是',
  `description`   TEXT            COMMENT '工作内容与成果描述',
  `sort_no`       INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at`    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_resume_id` (`resume_id`),
  KEY `idx_company` (`company_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='简历-工作实习经历';


-- 简历-项目经历（简历深挖追问最集中的区域）
CREATE TABLE IF NOT EXISTS `resume_project` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `resume_id`    BIGINT UNSIGNED NOT NULL COMMENT '简历ID',
  `project_name` VARCHAR(200)    NOT NULL DEFAULT '' COMMENT '项目名称',
  `role_name`    VARCHAR(100)    DEFAULT NULL COMMENT '担任角色',
  `start_date`   CHAR(7)         DEFAULT NULL COMMENT '开始时间YYYY-MM',
  `end_date`     CHAR(7)         DEFAULT NULL COMMENT '结束时间YYYY-MM',
  `tech_stack`   VARCHAR(500)    DEFAULT NULL COMMENT '技术栈/关键工具，逗号分隔',
  `description`  TEXT            COMMENT '项目描述',
  `my_contribution` TEXT         COMMENT '个人贡献（追问高频区）',
  `result_metric` VARCHAR(500)   DEFAULT NULL COMMENT '量化结果（追问高频区）',
  `sort_no`      INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_resume_id` (`resume_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='简历-项目经历';


-- 简历-技能
CREATE TABLE IF NOT EXISTS `resume_skill` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `resume_id`    BIGINT UNSIGNED NOT NULL COMMENT '简历ID',
  `skill_name`   VARCHAR(100)    NOT NULL COMMENT '技能名称',
  `proficiency`  VARCHAR(30)     DEFAULT NULL COMMENT '熟练度：了解/熟悉/熟练/精通',
  `category`     VARCHAR(50)     DEFAULT NULL COMMENT '技能分类：语言/框架/工具/软技能',
  `sort_no`      INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_resume_id` (`resume_id`),
  KEY `idx_skill_name` (`skill_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='简历-技能';


-- 简历-证书与获奖
CREATE TABLE IF NOT EXISTS `resume_award` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `resume_id`  BIGINT UNSIGNED NOT NULL COMMENT '简历ID',
  `award_name` VARCHAR(300)    NOT NULL COMMENT '证书/获奖名称',
  `issuer`     VARCHAR(200)    DEFAULT NULL COMMENT '颁发机构',
  `award_date` CHAR(7)         DEFAULT NULL COMMENT '获得时间YYYY-MM',
  `award_type` VARCHAR(20)     NOT NULL DEFAULT 'award' COMMENT '类型：cert-证书 award-获奖',
  `sort_no`    INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at` DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at` DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_resume_id` (`resume_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='简历-证书与获奖';


-- 简历诊断主表
CREATE TABLE IF NOT EXISTS `resume_diagnosis` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '诊断ID',
  `resume_id`      BIGINT UNSIGNED NOT NULL COMMENT '简历ID',
  `user_id`        BIGINT UNSIGNED NOT NULL COMMENT '用户ID（冗余，便于按用户查询）',
  `job_target_id`  BIGINT UNSIGNED DEFAULT NULL COMMENT '目标岗位ID，为空表示通用诊断',
  `total_score`    DECIMAL(5,2)    DEFAULT NULL COMMENT '综合得分0-100',
  `completeness`   DECIMAL(5,2)    DEFAULT NULL COMMENT '完整度得分0-100',
  `match_score`    DECIMAL(5,2)    DEFAULT NULL COMMENT '岗位匹配度得分0-100',
  `expression`     DECIMAL(5,2)    DEFAULT NULL COMMENT '表达质量得分0-100',
  `highlight_score` DECIMAL(5,2)   DEFAULT NULL COMMENT '亮点突出度得分0-100',
  `diagnosis_type` VARCHAR(20)     NOT NULL DEFAULT 'simple' COMMENT '诊断深度：simple-简版 full-完整版',
  `summary`        VARCHAR(1000)   DEFAULT NULL COMMENT '总体结论',
  `status`         TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-生成中 2-完成 3-失败',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_resume_id` (`resume_id`, `created_at`),
  KEY `idx_user_id` (`user_id`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='简历诊断主表';


-- 简历诊断问题明细（定位到具体段落，对应 F4-2/F4-3）
CREATE TABLE IF NOT EXISTS `resume_diagnosis_issue` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `diagnosis_id`    BIGINT UNSIGNED NOT NULL COMMENT '诊断ID',
  `section_type`    VARCHAR(30)     NOT NULL COMMENT '所属板块：education/experience/project/skill/award/global',
  `section_ref_id`  BIGINT UNSIGNED DEFAULT NULL COMMENT '关联板块记录ID',
  `issue_type`      VARCHAR(30)     NOT NULL COMMENT '问题类型：no_quantify-缺少量化 weak_verb-动词薄弱 irrelevant-与岗位无关 too_verbose-过于冗长 missing_key_skill-缺失关键技能',
  `severity`        TINYINT         NOT NULL DEFAULT 2 COMMENT '严重程度：1-提示 2-建议修改 3-必须修改',
  `original_text`   TEXT            COMMENT '问题原文摘录',
  `problem_desc`    VARCHAR(1000)   NOT NULL COMMENT '问题描述',
  `suggestion`      TEXT            COMMENT '修改建议',
  `rewritten_text`  TEXT            COMMENT 'AI改写示范',
  `is_vip_only`     TINYINT         NOT NULL DEFAULT 0 COMMENT '是否会员专属：0-否 1-是',
  `sort_no`         INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at`      DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_diagnosis_id` (`diagnosis_id`, `severity`),
  KEY `idx_section` (`section_type`, `section_ref_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='简历诊断问题明细';


-- 目标岗位表
CREATE TABLE IF NOT EXISTS `job_target` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '岗位ID',
  `user_id`        BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `job_title`      VARCHAR(100)    NOT NULL COMMENT '岗位名称',
  `company_name`   VARCHAR(200)    DEFAULT NULL COMMENT '目标公司（可空）',
  `industry`       VARCHAR(50)     DEFAULT NULL COMMENT '行业',
  `city`           VARCHAR(50)     DEFAULT NULL COMMENT '城市',
  `salary_range`   VARCHAR(50)     DEFAULT NULL COMMENT '薪资范围',
  `experience_req` VARCHAR(50)     DEFAULT NULL COMMENT '经验要求',
  `education_req`  VARCHAR(50)     DEFAULT NULL COMMENT '学历要求',
  `jd_raw`         TEXT            COMMENT '用户粘贴的JD原文',
  `jd_parsed_json` JSON            DEFAULT NULL COMMENT 'JD结构化解析结果',
  `source`         VARCHAR(20)     NOT NULL DEFAULT 'manual' COMMENT '来源：manual-手动填写 preset-岗位库选择',
  `preset_job_id`  BIGINT UNSIGNED DEFAULT NULL COMMENT '关联岗位库ID',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_at`     DATETIME(3)     DEFAULT NULL COMMENT '软删除时间',
  PRIMARY KEY (`id`),
  KEY `idx_user_deleted` (`user_id`, `deleted_at`, `created_at`),
  KEY `idx_job_title` (`job_title`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='目标岗位表';


-- JD技能要求明细（专业能力阶段逐项覆盖的输入，对应 F6 去重与覆盖控制）
CREATE TABLE IF NOT EXISTS `job_skill_requirement` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `job_target_id`  BIGINT UNSIGNED NOT NULL COMMENT '目标岗位ID',
  `require_name`   VARCHAR(200)    NOT NULL COMMENT '要求项名称（技能/能力/经验）',
  `require_type`   VARCHAR(20)     NOT NULL DEFAULT 'skill' COMMENT '类型：skill-技能 ability-能力 experience-经验 domain-业务领域',
  `importance`     TINYINT         NOT NULL DEFAULT 2 COMMENT '重要程度：1-加分项 2-要求项 3-核心项',
  `sort_no`        INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_job_target` (`job_target_id`, `importance`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='JD技能要求明细';


-- =====================================================================
-- 域 D：面试执行（对应需求 F5 / F6 / F7 / F8）
-- =====================================================================

-- 面试官人设配置表
CREATE TABLE IF NOT EXISTS `interview_persona` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '人设ID',
  `persona_code` VARCHAR(30)     NOT NULL COMMENT '人设编码：pressure/guide/expert/hr',
  `persona_name` VARCHAR(50)     NOT NULL COMMENT '人设名称：压力型/温和引导型/技术专家型/HR风格型',
  `description`  VARCHAR(500)    DEFAULT NULL COMMENT '人设描述（展示给用户）',
  `style_prompt` TEXT            NOT NULL COMMENT '人设System Prompt',
  `is_vip_only`  TINYINT         NOT NULL DEFAULT 0 COMMENT '是否会员专属：0-否 1-是',
  `sort_no`      INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `enabled`      TINYINT         NOT NULL DEFAULT 1 COMMENT '是否启用：0-停用 1-启用',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_persona_code` (`persona_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='面试官人设配置表';


-- 音色配置表
CREATE TABLE IF NOT EXISTS `tts_voice` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '音色ID',
  `voice_code`    VARCHAR(30)     NOT NULL COMMENT '音色编码',
  `voice_name`    VARCHAR(50)     NOT NULL COMMENT '音色名称',
  `gender`        VARCHAR(10)     NOT NULL DEFAULT 'male' COMMENT '性别：male/female',
  `vendor`        VARCHAR(30)     NOT NULL DEFAULT '' COMMENT '供应商标识',
  `vendor_voice_id` VARCHAR(100)  NOT NULL DEFAULT '' COMMENT '供应商音色ID',
  `sample_url`    VARCHAR(500)    DEFAULT NULL COMMENT '试听音频URL',
  `is_vip_only`   TINYINT         NOT NULL DEFAULT 0 COMMENT '是否会员专属：0-否 1-是',
  `sort_no`       INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `enabled`       TINYINT         NOT NULL DEFAULT 1 COMMENT '是否启用：0-停用 1-启用',
  `created_at`    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`    DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_voice_code` (`voice_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='音色配置表';


-- 面试场次表（核心业务表）
CREATE TABLE IF NOT EXISTS `interview_session` (
  `id`                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '场次ID',
  `session_no`        VARCHAR(64)     NOT NULL COMMENT '场次编号（对外）',
  `user_id`           BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `resume_id`         BIGINT UNSIGNED NOT NULL COMMENT '使用的简历ID',
  `job_target_id`     BIGINT UNSIGNED DEFAULT NULL COMMENT '目标岗位ID',
  `persona_code`      VARCHAR(30)     NOT NULL COMMENT '面试官人设编码',
  `difficulty`        VARCHAR(20)     NOT NULL DEFAULT 'junior' COMMENT '难度：junior-初级 middle-中级 senior-高级',
  `voice_code`        VARCHAR(30)     NOT NULL DEFAULT '' COMMENT '音色编码',
  `status`            TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-进行中 2-报告生成中 3-已完成 4-报告失败 5-中途退出 6-异常终止',
  `current_stage`     VARCHAR(20)     NOT NULL DEFAULT 'P1' COMMENT '当前阶段：P1-P5',
  `plan_question_count` INT           NOT NULL DEFAULT 0 COMMENT '计划总题量',
  `question_count`    INT             NOT NULL DEFAULT 0 COMMENT '实际已问题量',
  `answered_count`    INT             NOT NULL DEFAULT 0 COMMENT '有效作答数',
  `total_duration_ms` INT UNSIGNED    NOT NULL DEFAULT 0 COMMENT '面试总时长（毫秒）',
  `end_reason`        VARCHAR(30)     DEFAULT NULL COMMENT '结束原因：normal-正常完成 user_exit-用户退出 timeout-超时 system_error-系统异常',
  `client_info`       JSON            DEFAULT NULL COMMENT '客户端环境快照（浏览器/设备/网络）',
  `started_at`        DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '开始时间',
  `ended_at`          DATETIME(3)     DEFAULT NULL COMMENT '结束时间',
  `created_at`        DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`        DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_at`        DATETIME(3)     DEFAULT NULL COMMENT '软删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_session_no` (`session_no`),
  KEY `idx_user_created` (`user_id`, `deleted_at`, `created_at`),
  KEY `idx_status_stage` (`status`, `current_stage`),
  KEY `idx_started_at` (`started_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='面试场次表';


-- 考察点清单表（开面时预生成，防止AI临场跑偏，对应 F6-1）
CREATE TABLE IF NOT EXISTS `interview_plan_point` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `session_id`   BIGINT UNSIGNED NOT NULL COMMENT '场次ID',
  `stage`        VARCHAR(20)     NOT NULL COMMENT '所属阶段：P1-P5',
  `seq`          INT             NOT NULL COMMENT '阶段内序号',
  `point_name`   VARCHAR(300)    NOT NULL COMMENT '考察点名称',
  `source`       VARCHAR(20)     NOT NULL DEFAULT 'general' COMMENT '来源：resume-简历 jd-岗位JD general-通用 behavior-行为题库',
  `ref_type`     VARCHAR(30)     DEFAULT NULL COMMENT '关联实体类型：experience/project/skill/education/requirement',
  `ref_id`       BIGINT UNSIGNED DEFAULT NULL COMMENT '关联实体ID',
  `status`       TINYINT         NOT NULL DEFAULT 0 COMMENT '状态：0-待考察 1-已覆盖 2-已跳过',
  `cover_question_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '覆盖该考察点的题目ID',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_session_stage` (`session_id`, `stage`, `seq`),
  KEY `idx_session_status` (`session_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='考察点清单表';


-- 阶段进度表（记录各阶段实际执行情况，对应 F6-2）
CREATE TABLE IF NOT EXISTS `interview_stage_progress` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `session_id`     BIGINT UNSIGNED NOT NULL COMMENT '场次ID',
  `stage`          VARCHAR(20)     NOT NULL COMMENT '阶段：P1-P5',
  `stage_name`     VARCHAR(50)     NOT NULL COMMENT '阶段名称',
  `planned_count`  INT             NOT NULL DEFAULT 0 COMMENT '计划题量',
  `actual_count`   INT             NOT NULL DEFAULT 0 COMMENT '实际题量',
  `follow_up_count` INT            NOT NULL DEFAULT 0 COMMENT '追问次数',
  `duration_ms`    INT UNSIGNED    NOT NULL DEFAULT 0 COMMENT '阶段耗时（毫秒）',
  `status`         TINYINT         NOT NULL DEFAULT 0 COMMENT '状态：0-未开始 1-进行中 2-已完成',
  `started_at`     DATETIME(3)     DEFAULT NULL COMMENT '阶段开始时间',
  `ended_at`       DATETIME(3)     DEFAULT NULL COMMENT '阶段结束时间',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_session_stage` (`session_id`, `stage`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='面试阶段进度表';


-- 题目表（追问以新题形式落库，通过 parent_question_id 关联）
CREATE TABLE IF NOT EXISTS `interview_question` (
  `id`                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '题目ID',
  `session_id`        BIGINT UNSIGNED NOT NULL COMMENT '场次ID',
  `stage`             VARCHAR(20)     NOT NULL COMMENT '阶段：P1-P5',
  `seq`               INT             NOT NULL COMMENT '场次内全局序号',
  `stage_seq`         INT             NOT NULL DEFAULT 0 COMMENT '阶段内序号',
  `parent_question_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '父题目ID（追问时非空）',
  `round_no`          INT             NOT NULL DEFAULT 1 COMMENT '追问轮次：1-首问 2-第一次追问 3-第二次追问',
  `content`           VARCHAR(2000)   NOT NULL COMMENT '题面文本',
  `exam_point`        VARCHAR(300)    DEFAULT NULL COMMENT '考察点（AI生成时携带，供评分使用）',
  `plan_point_id`     BIGINT UNSIGNED DEFAULT NULL COMMENT '关联考察点ID',
  `source`            VARCHAR(20)     NOT NULL DEFAULT 'ai' COMMENT '来源：ai-AI生成 bank-题库 fallback-兜底题库',
  `bank_question_id`  BIGINT UNSIGNED DEFAULT NULL COMMENT '来源题库题目ID',
  `llm_model`         VARCHAR(50)     DEFAULT NULL COMMENT '生成使用的模型标识',
  `prompt_version`    VARCHAR(30)     DEFAULT NULL COMMENT '提示词版本（可追溯）',
  `generate_cost_ms`  INT             DEFAULT NULL COMMENT '生成耗时（毫秒）',
  `asked_at`          DATETIME(3)     DEFAULT NULL COMMENT '播报时间',
  `created_at`        DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_session_seq` (`session_id`, `seq`),
  KEY `idx_session_stage` (`session_id`, `stage`),
  KEY `idx_parent` (`parent_question_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='面试题目表';


-- 作答表（每题一答，重说时更新）
CREATE TABLE IF NOT EXISTS `interview_answer` (
  `id`                 BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '作答ID',
  `session_id`         BIGINT UNSIGNED NOT NULL COMMENT '场次ID（冗余，便于按场次统计）',
  `question_id`        BIGINT UNSIGNED NOT NULL COMMENT '题目ID',
  `user_id`            BIGINT UNSIGNED NOT NULL COMMENT '用户ID（冗余，便于合规删除扫描）',
  `input_mode`         VARCHAR(10)     NOT NULL DEFAULT 'voice' COMMENT '输入方式：voice-语音 text-文字降级',
  `audio_url`          VARCHAR(500)    DEFAULT NULL COMMENT '音频对象存储URL（加密）',
  `audio_size`         INT UNSIGNED    DEFAULT NULL COMMENT '音频大小（字节）',
  `audio_expire_at`    DATETIME(3)     DEFAULT NULL COMMENT '音频到期清理时间（90天，供定时任务扫描）',
  `audio_purged`       TINYINT         NOT NULL DEFAULT 0 COMMENT '音频是否已清理：0-否 1-已清理（回放降级为文字）',
  `transcript`         TEXT            COMMENT 'ASR转写文本',
  `transcript_fixed`   TEXT            COMMENT '用户/系统校正后的转写文本（评分以此为准）',
  `status`             TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-正常作答 2-空答 3-用户跳过 4-转写失败',
  `duration_ms`        INT UNSIGNED    NOT NULL DEFAULT 0 COMMENT '作答时长（毫秒）',
  `first_response_ms`  INT UNSIGNED    DEFAULT NULL COMMENT '思考时长：题目播报结束到开口的间隔（毫秒）',
  `word_count`         INT             NOT NULL DEFAULT 0 COMMENT '作答字数',
  `speech_rate`        DECIMAL(6,2)    DEFAULT NULL COMMENT '语速（字/分钟）',
  `pause_count`        INT             NOT NULL DEFAULT 0 COMMENT '停顿次数',
  `max_pause_ms`       INT UNSIGNED    DEFAULT NULL COMMENT '最长停顿时长（毫秒）',
  `filler_word_count`  INT             NOT NULL DEFAULT 0 COMMENT '填充词总次数（嗯、那个、就是…）',
  `asr_vendor`         VARCHAR(30)     DEFAULT NULL COMMENT 'ASR供应商',
  `answered_at`        DATETIME(3)     DEFAULT NULL COMMENT '作答完成时间',
  `created_at`         DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`         DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_question_id` (`question_id`),
  KEY `idx_session_id` (`session_id`),
  KEY `idx_user_created` (`user_id`, `created_at`),
  KEY `idx_audio_expire` (`audio_expire_at`, `audio_purged`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='面试作答表';


-- 填充词明细表（支撑回放标注「口头禅密集」的精确定位）
CREATE TABLE IF NOT EXISTS `answer_filler_word` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `answer_id`  BIGINT UNSIGNED NOT NULL COMMENT '作答ID',
  `word`       VARCHAR(30)     NOT NULL COMMENT '填充词',
  `hit_count`  INT             NOT NULL DEFAULT 1 COMMENT '出现次数',
  `positions`  JSON            DEFAULT NULL COMMENT '出现时间点数组（毫秒），如 [3200,5800]',
  `created_at` DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_answer_id` (`answer_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='作答填充词明细表';


-- 回放标注表（对应 F9-3 逐题回放与问题标注）
CREATE TABLE IF NOT EXISTS `answer_annotation` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '标注ID',
  `answer_id`   BIGINT UNSIGNED NOT NULL COMMENT '作答ID',
  `session_id`  BIGINT UNSIGNED NOT NULL COMMENT '场次ID（冗余）',
  `start_ms`    INT UNSIGNED    NOT NULL DEFAULT 0 COMMENT '标注起始时间点（毫秒）',
  `end_ms`      INT UNSIGNED    DEFAULT NULL COMMENT '标注结束时间点（毫秒）',
  `annot_type`  VARCHAR(30)     NOT NULL COMMENT '标注类型：long_pause-长停顿 filler-口头禅 off_topic-跑题 no_detail-缺乏细节 no_data-缺少量化 unclear_role-角色不清 highlight-高光时刻',
  `polarity`    TINYINT         NOT NULL DEFAULT 2 COMMENT '性质：1-正面 2-待改进',
  `severity`    TINYINT         NOT NULL DEFAULT 2 COMMENT '严重程度：1-轻微 2-中等 3-严重',
  `excerpt`     VARCHAR(1000)   DEFAULT NULL COMMENT '对应原话摘录（评分须附证据）',
  `comment`     VARCHAR(1000)   NOT NULL COMMENT '标注说明',
  `sort_no`     INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_answer_id` (`answer_id`, `start_ms`),
  KEY `idx_session_type` (`session_id`, `annot_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='作答回放标注表';


-- =====================================================================
-- 域 E：评估与报告（对应需求 F9）
-- =====================================================================

-- 评分维度配置表（权重可配置，无需改代码）
CREATE TABLE IF NOT EXISTS `eval_dimension` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '维度ID',
  `dimension_code` VARCHAR(30)     NOT NULL COMMENT '维度编码',
  `dimension_name` VARCHAR(50)     NOT NULL COMMENT '维度名称',
  `weight`         DECIMAL(5,2)    NOT NULL COMMENT '权重百分比（合计应为100）',
  `description`    VARCHAR(500)    DEFAULT NULL COMMENT '维度说明',
  `score_source`   VARCHAR(20)     NOT NULL DEFAULT 'llm' COMMENT '评分来源：llm-大模型语义评估 speech-语音特征 hybrid-混合',
  `sort_no`        INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `enabled`        TINYINT         NOT NULL DEFAULT 1 COMMENT '是否启用：0-停用 1-启用',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_dimension_code` (`dimension_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='评分维度配置表';


-- 评估报告主表
CREATE TABLE IF NOT EXISTS `evaluation_report` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '报告ID',
  `report_no`       VARCHAR(64)     NOT NULL COMMENT '报告编号（对外）',
  `session_id`      BIGINT UNSIGNED NOT NULL COMMENT '场次ID',
  `user_id`         BIGINT UNSIGNED NOT NULL COMMENT '用户ID（冗余）',
  `job_target_id`   BIGINT UNSIGNED DEFAULT NULL COMMENT '目标岗位ID快照',
  `total_score`     DECIMAL(5,2)    DEFAULT NULL COMMENT '综合得分0-100',
  `grade`           VARCHAR(5)      DEFAULT NULL COMMENT '等级：A/B/C/D',
  `match_rate`      DECIMAL(5,2)    DEFAULT NULL COMMENT '岗位匹配度0-100',
  `summary`         VARCHAR(2000)   DEFAULT NULL COMMENT '一句话总评',
  `strength_note`   VARCHAR(2000)   DEFAULT NULL COMMENT '优势总结',
  `weakness_note`   VARCHAR(2000)   DEFAULT NULL COMMENT '短板总结',
  `status`          TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-生成中 2-已完成 3-失败',
  `retry_count`     INT             NOT NULL DEFAULT 0 COMMENT '重试次数（上限3）',
  `fail_reason`     VARCHAR(500)    DEFAULT NULL COMMENT '失败原因',
  `llm_model`       VARCHAR(50)     DEFAULT NULL COMMENT '评分使用模型',
  `prompt_version`  VARCHAR(30)     DEFAULT NULL COMMENT '评分提示词版本',
  `share_token`     VARCHAR(64)     DEFAULT NULL COMMENT '分享令牌，为空表示未开启分享',
  `share_expire_at` DATETIME(3)     DEFAULT NULL COMMENT '分享链接过期时间',
  `share_enabled`   TINYINT         NOT NULL DEFAULT 0 COMMENT '是否开启分享：0-否 1-是',
  `generated_at`    DATETIME(3)     DEFAULT NULL COMMENT '生成完成时间',
  `created_at`      DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`      DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_at`      DATETIME(3)     DEFAULT NULL COMMENT '软删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_session_id` (`session_id`),
  UNIQUE KEY `uk_report_no` (`report_no`),
  KEY `idx_user_created` (`user_id`, `deleted_at`, `created_at`),
  KEY `idx_status` (`status`, `retry_count`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='评估报告主表';


-- 报告维度得分表（雷达图数据源）
CREATE TABLE IF NOT EXISTS `report_dimension_score` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `report_id`      BIGINT UNSIGNED NOT NULL COMMENT '报告ID',
  `dimension_code` VARCHAR(30)     NOT NULL COMMENT '维度编码',
  `dimension_name` VARCHAR(50)     NOT NULL COMMENT '维度名称快照',
  `score`          DECIMAL(5,2)    NOT NULL COMMENT '维度得分0-100',
  `weight`         DECIMAL(5,2)    NOT NULL COMMENT '当时权重快照',
  `weighted_score` DECIMAL(6,2)    NOT NULL COMMENT '加权得分',
  `evidence`       VARCHAR(2000)   DEFAULT NULL COMMENT '评分依据（须引用原话或时间片段）',
  `comment`        VARCHAR(1000)   DEFAULT NULL COMMENT '维度评语',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_report_dim` (`report_id`, `dimension_code`),
  KEY `idx_dim_score` (`dimension_code`, `score`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='报告维度得分表';


-- 逐题点评表
CREATE TABLE IF NOT EXISTS `report_question_review` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `report_id`    BIGINT UNSIGNED NOT NULL COMMENT '报告ID',
  `question_id`  BIGINT UNSIGNED NOT NULL COMMENT '题目ID',
  `stage`        VARCHAR(20)     DEFAULT NULL COMMENT '所属阶段快照',
  `score`        DECIMAL(5,2)    DEFAULT NULL COMMENT '单题得分0-100',
  `hit_point`    VARCHAR(1000)   DEFAULT NULL COMMENT '答到点上的内容',
  `miss_point`   VARCHAR(1000)   DEFAULT NULL COMMENT '未答到的内容',
  `comment`      VARCHAR(2000)   NOT NULL COMMENT '逐题点评',
  `is_highlight` TINYINT         NOT NULL DEFAULT 0 COMMENT '是否高光时刻：0-否 1-是',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_report_question` (`report_id`, `question_id`),
  KEY `idx_highlight` (`report_id`, `is_highlight`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='报告逐题点评表';


-- AI优化回答范例表（对应 F9-4）
CREATE TABLE IF NOT EXISTS `answer_reference` (
  `id`               BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `answer_id`        BIGINT UNSIGNED NOT NULL COMMENT '作答ID',
  `report_id`        BIGINT UNSIGNED DEFAULT NULL COMMENT '所属报告ID',
  `original_excerpt` TEXT            COMMENT '原回答摘录',
  `optimized_answer` TEXT            NOT NULL COMMENT 'AI优化后的示范回答',
  `explanation`      VARCHAR(2000)   DEFAULT NULL COMMENT '改动说明：改了什么、为什么',
  `is_vip_only`      TINYINT         NOT NULL DEFAULT 0 COMMENT '是否会员专属：0-否 1-是',
  `created_at`       DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_answer_id` (`answer_id`),
  KEY `idx_report_id` (`report_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='AI优化回答范例表';


-- 岗位匹配度明细表
CREATE TABLE IF NOT EXISTS `report_match_item` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `report_id`      BIGINT UNSIGNED NOT NULL COMMENT '报告ID',
  `require_name`   VARCHAR(200)    NOT NULL COMMENT '岗位要求项名称',
  `require_type`   VARCHAR(20)     NOT NULL DEFAULT 'skill' COMMENT '类型：skill/ability/experience/domain',
  `match_status`   VARCHAR(20)     NOT NULL COMMENT '匹配状态：matched-已具备 partial-部分具备 missing-缺失',
  `importance`     TINYINT         NOT NULL DEFAULT 2 COMMENT '重要程度：1-加分项 2-要求项 3-核心项',
  `evidence`       VARCHAR(1000)   DEFAULT NULL COMMENT '匹配/缺失依据（引用简历或作答原话）',
  `advice`         VARCHAR(1000)   DEFAULT NULL COMMENT '补齐建议',
  `sort_no`        INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_report_status` (`report_id`, `match_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='岗位匹配度明细表';


-- 改进建议表
CREATE TABLE IF NOT EXISTS `report_suggestion` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `report_id`      BIGINT UNSIGNED NOT NULL COMMENT '报告ID',
  `seq`            INT             NOT NULL DEFAULT 0 COMMENT '序号',
  `dimension_code` VARCHAR(30)     DEFAULT NULL COMMENT '关联的薄弱维度编码',
  `title`          VARCHAR(200)    NOT NULL COMMENT '建议标题',
  `content`        VARCHAR(2000)   NOT NULL COMMENT '建议内容（可执行）',
  `priority`       TINYINT         NOT NULL DEFAULT 2 COMMENT '优先级：1-最高 2-中 3-低',
  `action_type`    VARCHAR(30)     DEFAULT NULL COMMENT '行动类型：practice-专项练习 learn-学习资料 fix_resume-修改简历',
  `action_ref_id`  BIGINT UNSIGNED DEFAULT NULL COMMENT '关联行动对象ID（题库/文章）',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_report_seq` (`report_id`, `seq`),
  KEY `idx_dimension` (`dimension_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='报告改进建议表';


-- =====================================================================
-- 域 F：成长档案与导出（对应需求 F10 / F11）
-- =====================================================================

-- 能力快照表（每场面试后归档一份，成长趋势曲线数据源）
CREATE TABLE IF NOT EXISTS `capability_snapshot` (
  `id`             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '快照ID',
  `user_id`        BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `session_id`     BIGINT UNSIGNED NOT NULL COMMENT '场次ID',
  `report_id`      BIGINT UNSIGNED NOT NULL COMMENT '报告ID',
  `job_title`      VARCHAR(100)    DEFAULT NULL COMMENT '当时目标岗位名称快照',
  `total_score`    DECIMAL(5,2)    NOT NULL COMMENT '综合得分',
  `dimension_json` JSON            NOT NULL COMMENT '六维得分明细 {"professional_depth":82,...}',
  `weakest_dim`    VARCHAR(30)     DEFAULT NULL COMMENT '最弱维度编码（冗余，便于查询）',
  `snapshot_date`  DATE            NOT NULL COMMENT '快照日期（趋势曲线X轴）',
  `created_at`     DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_session_id` (`session_id`),
  KEY `idx_user_date` (`user_id`, `snapshot_date`),
  KEY `idx_weakest` (`user_id`, `weakest_dim`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='能力快照表';


-- 导出任务表（PDF导出，对应 F11）
CREATE TABLE IF NOT EXISTS `export_task` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '任务ID',
  `user_id`      BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `biz_type`     VARCHAR(20)     NOT NULL DEFAULT 'report' COMMENT '业务类型：report-面试报告 resume-简历',
  `biz_id`       BIGINT UNSIGNED NOT NULL COMMENT '业务ID',
  `file_url`     VARCHAR(500)    DEFAULT NULL COMMENT '生成文件URL',
  `file_expire_at` DATETIME(3)   DEFAULT NULL COMMENT '文件下载过期时间（默认7天）',
  `options_json` JSON            DEFAULT NULL COMMENT '导出配置（是否含转写全文/AI范例）',
  `status`       TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-生成中 2-成功 3-失败',
  `fail_reason`  VARCHAR(500)    DEFAULT NULL COMMENT '失败原因',
  `finished_at`  DATETIME(3)     DEFAULT NULL COMMENT '完成时间',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_user_created` (`user_id`, `created_at`),
  KEY `idx_biz` (`biz_type`, `biz_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='导出任务表';


-- =====================================================================
-- 域 G：内容中心（对应需求 F12）
-- =====================================================================

-- 岗位题库表（同时作为LLM故障时的兜底题源）
CREATE TABLE IF NOT EXISTS `question_bank` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '题目ID',
  `job_title`    VARCHAR(100)    NOT NULL COMMENT '适用岗位',
  `industry`     VARCHAR(50)     DEFAULT NULL COMMENT '行业',
  `stage`        VARCHAR(20)     NOT NULL DEFAULT 'P3' COMMENT '适用阶段：P1-P5',
  `question_type` VARCHAR(30)    NOT NULL DEFAULT 'professional' COMMENT '题型：self_intro-自我介绍 professional-专业 behavior-行为 scenario-情景 pressure-压力',
  `difficulty`   VARCHAR(20)     NOT NULL DEFAULT 'middle' COMMENT '难度：junior/middle/senior',
  `content`      VARCHAR(2000)   NOT NULL COMMENT '题面',
  `exam_point`   VARCHAR(300)    DEFAULT NULL COMMENT '考察点',
  `answer_hint`  TEXT            COMMENT '答题要点提示',
  `tags`         VARCHAR(300)    DEFAULT NULL COMMENT '标签，逗号分隔',
  `hot_score`    INT             NOT NULL DEFAULT 0 COMMENT '热度/使用次数',
  `status`       TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：0-下架 1-上架',
  `created_by`   BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人（管理员ID）',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_job_stage` (`job_title`, `stage`, `status`),
  KEY `idx_type_diff` (`question_type`, `difficulty`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='岗位题库表';


-- 面经表
CREATE TABLE IF NOT EXISTS `experience_post` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '面经ID',
  `title`        VARCHAR(300)    NOT NULL COMMENT '标题',
  `company_name` VARCHAR(200)    DEFAULT NULL COMMENT '公司',
  `job_title`    VARCHAR(100)    DEFAULT NULL COMMENT '岗位',
  `industry`     VARCHAR(50)     DEFAULT NULL COMMENT '行业',
  `summary`      VARCHAR(1000)   DEFAULT NULL COMMENT '摘要',
  `content`      MEDIUMTEXT      NOT NULL COMMENT '正文',
  `tags`         VARCHAR(300)    DEFAULT NULL COMMENT '标签，逗号分隔',
  `view_count`   INT             NOT NULL DEFAULT 0 COMMENT '浏览量',
  `like_count`   INT             NOT NULL DEFAULT 0 COMMENT '点赞数',
  `status`       TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：0-下架 1-上架',
  `published_at` DATETIME(3)     DEFAULT NULL COMMENT '发布时间',
  `created_by`   BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人（管理员ID）',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_company_job` (`company_name`, `job_title`, `status`),
  KEY `idx_published` (`status`, `published_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='面经表';


-- 面试技巧知识库表
CREATE TABLE IF NOT EXISTS `knowledge_article` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '文章ID',
  `title`        VARCHAR(300)    NOT NULL COMMENT '标题',
  `category`     VARCHAR(50)     NOT NULL COMMENT '分类：star-结构化表达 self_intro-自我介绍 behavior-行为面试 pressure-压力应对 resume-简历技巧 mindset-心态',
  `dimension_code` VARCHAR(30)   DEFAULT NULL COMMENT '关联的提升维度（用于按薄弱维度推荐）',
  `summary`      VARCHAR(1000)   DEFAULT NULL COMMENT '摘要',
  `content`      MEDIUMTEXT      NOT NULL COMMENT '正文',
  `tags`         VARCHAR(300)    DEFAULT NULL COMMENT '标签，逗号分隔',
  `read_minutes` INT             DEFAULT NULL COMMENT '预计阅读时长（分钟）',
  `view_count`   INT             NOT NULL DEFAULT 0 COMMENT '浏览量',
  `sort_no`      INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `status`       TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：0-下架 1-上架',
  `published_at` DATETIME(3)     DEFAULT NULL COMMENT '发布时间',
  `created_by`   BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人（管理员ID）',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_category_status` (`category`, `status`, `sort_no`),
  KEY `idx_dimension` (`dimension_code`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='面试技巧知识库表';


-- =====================================================================
-- 域 H：合规与运营（对应需求 F14 / F15）
-- =====================================================================

-- 数据删除任务表（用户行使删除权，级联清理，对应 F14-4）
CREATE TABLE IF NOT EXISTS `data_deletion_task` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '任务ID',
  `user_id`      BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `target_type`  VARCHAR(30)     NOT NULL COMMENT '目标类型：session-单场面试 resume-简历 account-整个账号',
  `target_id`    BIGINT UNSIGNED DEFAULT NULL COMMENT '目标ID（账号级删除时为空）',
  `scope_json`   JSON            DEFAULT NULL COMMENT '清理范围明细（含对象存储key列表）',
  `status`       TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-待执行 2-执行中 3-已完成 4-失败',
  `execute_at`   DATETIME(3)     NOT NULL COMMENT '计划执行时间（宽限期到期时）',
  `attempt_count` INT            NOT NULL DEFAULT 0 COMMENT '尝试次数',
  `fail_reason`  VARCHAR(500)    DEFAULT NULL COMMENT '失败原因',
  `finished_at`  DATETIME(3)     DEFAULT NULL COMMENT '完成时间',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_status_execute` (`status`, `execute_at`),
  KEY `idx_user_id` (`user_id`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='数据删除任务表';


-- 操作审计日志表（对应 F14-8，保留6个月）
CREATE TABLE IF NOT EXISTS `audit_log` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '日志ID',
  `operator_type` VARCHAR(20)   NOT NULL COMMENT '操作者类型：user-前台用户 admin-管理员 system-系统',
  `operator_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '操作者ID',
  `action`      VARCHAR(50)     NOT NULL COMMENT '动作：view_resume/export_report/delete_data/login/view_report',
  `target_type` VARCHAR(50)     DEFAULT NULL COMMENT '对象类型',
  `target_id`   BIGINT UNSIGNED DEFAULT NULL COMMENT '对象ID',
  `detail`      VARCHAR(1000)   DEFAULT NULL COMMENT '操作详情',
  `ip`          VARCHAR(64)     DEFAULT NULL COMMENT 'IP',
  `user_agent`  VARCHAR(500)    DEFAULT NULL COMMENT 'UA',
  `created_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_operator` (`operator_type`, `operator_id`, `created_at`),
  KEY `idx_created_at` (`created_at`),
  KEY `idx_target` (`target_type`, `target_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='操作审计日志表';


-- 管理员表
CREATE TABLE IF NOT EXISTS `admin_user` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '管理员ID',
  `username`     VARCHAR(50)     NOT NULL COMMENT '登录账号',
  `password_hash` VARCHAR(128)   NOT NULL COMMENT '密码哈希(bcrypt)',
  `real_name`    VARCHAR(50)     DEFAULT NULL COMMENT '姓名',
  `role`         VARCHAR(30)     NOT NULL DEFAULT 'operator' COMMENT '角色：super-超级管理员 operator-内容运营 finance-财务 reviewer-质量抽检',
  `status`       TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1-启用 2-禁用',
  `last_login_at` DATETIME(3)    DEFAULT NULL COMMENT '最近登录时间',
  `last_login_ip` VARCHAR(64)    DEFAULT NULL COMMENT '最近登录IP',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='管理员表';


-- 提示词配置表（人设/评分Rubric/追问规则版本管理，对应 F15-5）
CREATE TABLE IF NOT EXISTS `prompt_config` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '配置ID',
  `prompt_key`   VARCHAR(50)     NOT NULL COMMENT '配置键：question_gen-题目生成 follow_up-追问决策 scoring-评分Rubric reference-范例生成 resume_parse-简历解析 diagnose-简历诊断',
  `version`      VARCHAR(20)     NOT NULL COMMENT '版本号',
  `title`        VARCHAR(200)    DEFAULT NULL COMMENT '标题',
  `content`      MEDIUMTEXT      NOT NULL COMMENT '提示词内容',
  `gray_ratio`   INT             NOT NULL DEFAULT 0 COMMENT '灰度比例0-100',
  `status`       TINYINT         NOT NULL DEFAULT 0 COMMENT '状态：0-草稿 1-已上线 2-已下线',
  `remark`       VARCHAR(500)    DEFAULT NULL COMMENT '变更说明',
  `created_by`   BIGINT UNSIGNED DEFAULT NULL COMMENT '创建人（管理员ID）',
  `created_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`   DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_key_version` (`prompt_key`, `version`),
  KEY `idx_key_status` (`prompt_key`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='提示词配置表';


-- 站内消息表（报告生成完成、会员到期提醒等通知）
CREATE TABLE IF NOT EXISTS `user_message` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '消息ID',
  `user_id`     BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  `msg_type`    VARCHAR(30)     NOT NULL COMMENT '消息类型：report_done-报告完成 vip_expire-会员到期 system-系统通知 quota_low-额度不足',
  `title`       VARCHAR(200)    NOT NULL COMMENT '标题',
  `content`     VARCHAR(1000)   DEFAULT NULL COMMENT '内容',
  `biz_type`    VARCHAR(30)     DEFAULT NULL COMMENT '关联业务类型',
  `biz_id`      BIGINT UNSIGNED DEFAULT NULL COMMENT '关联业务ID',
  `is_read`     TINYINT         NOT NULL DEFAULT 0 COMMENT '是否已读：0-未读 1-已读',
  `read_at`     DATETIME(3)     DEFAULT NULL COMMENT '阅读时间',
  `created_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_user_read` (`user_id`, `is_read`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='站内消息表';


-- =====================================================================
-- 域 I：系统支撑
-- =====================================================================

-- 数据字典表
CREATE TABLE IF NOT EXISTS `sys_dict` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '字典ID',
  `dict_code`   VARCHAR(50)     NOT NULL COMMENT '字典编码',
  `dict_name`   VARCHAR(100)    NOT NULL COMMENT '字典名称',
  `description` VARCHAR(500)    DEFAULT NULL COMMENT '说明',
  `created_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at`  DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_dict_code` (`dict_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='数据字典表';


-- 数据字典项表
CREATE TABLE IF NOT EXISTS `sys_dict_item` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '字典项ID',
  `dict_code`  VARCHAR(50)     NOT NULL COMMENT '字典编码',
  `item_value` VARCHAR(50)     NOT NULL COMMENT '项值',
  `item_label` VARCHAR(100)    NOT NULL COMMENT '显示名称',
  `sort_no`    INT             NOT NULL DEFAULT 0 COMMENT '排序号',
  `enabled`    TINYINT         NOT NULL DEFAULT 1 COMMENT '是否启用：0-停用 1-启用',
  `created_at` DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_at` DATETIME(3)     NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_dict_value` (`dict_code`, `item_value`),
  KEY `idx_dict_code` (`dict_code`, `sort_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='数据字典项表';


-- =====================================================================
-- 外键约束（生产分库分表场景可去除，由应用层保证一致性）
-- =====================================================================

ALTER TABLE `user_auth`               ADD CONSTRAINT `fk_auth_user`        FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `user_consent`            ADD CONSTRAINT `fk_consent_user`     FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `user_subscription`       ADD CONSTRAINT `fk_sub_user`         FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `usage_quota`             ADD CONSTRAINT `fk_quota_user`       FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `order_info`              ADD CONSTRAINT `fk_order_user`       FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `payment_record`          ADD CONSTRAINT `fk_pay_order`        FOREIGN KEY (`order_id`)       REFERENCES `order_info` (`id`);

ALTER TABLE `resume`                  ADD CONSTRAINT `fk_resume_user`      FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `resume_education`        ADD CONSTRAINT `fk_edu_resume`       FOREIGN KEY (`resume_id`)      REFERENCES `resume` (`id`) ON DELETE CASCADE;
ALTER TABLE `resume_experience`       ADD CONSTRAINT `fk_exp_resume`       FOREIGN KEY (`resume_id`)      REFERENCES `resume` (`id`) ON DELETE CASCADE;
ALTER TABLE `resume_project`          ADD CONSTRAINT `fk_proj_resume`      FOREIGN KEY (`resume_id`)      REFERENCES `resume` (`id`) ON DELETE CASCADE;
ALTER TABLE `resume_skill`            ADD CONSTRAINT `fk_skill_resume`     FOREIGN KEY (`resume_id`)      REFERENCES `resume` (`id`) ON DELETE CASCADE;
ALTER TABLE `resume_award`            ADD CONSTRAINT `fk_award_resume`     FOREIGN KEY (`resume_id`)      REFERENCES `resume` (`id`) ON DELETE CASCADE;
ALTER TABLE `resume_diagnosis`        ADD CONSTRAINT `fk_diag_resume`      FOREIGN KEY (`resume_id`)      REFERENCES `resume` (`id`);
ALTER TABLE `resume_diagnosis_issue`  ADD CONSTRAINT `fk_issue_diag`       FOREIGN KEY (`diagnosis_id`)   REFERENCES `resume_diagnosis` (`id`) ON DELETE CASCADE;

ALTER TABLE `job_target`              ADD CONSTRAINT `fk_job_user`         FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `job_skill_requirement`   ADD CONSTRAINT `fk_req_job`          FOREIGN KEY (`job_target_id`)  REFERENCES `job_target` (`id`) ON DELETE CASCADE;

ALTER TABLE `interview_session`       ADD CONSTRAINT `fk_session_user`     FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `interview_plan_point`    ADD CONSTRAINT `fk_point_session`    FOREIGN KEY (`session_id`)     REFERENCES `interview_session` (`id`) ON DELETE CASCADE;
ALTER TABLE `interview_stage_progress` ADD CONSTRAINT `fk_progress_session` FOREIGN KEY (`session_id`)    REFERENCES `interview_session` (`id`) ON DELETE CASCADE;
ALTER TABLE `interview_question`      ADD CONSTRAINT `fk_question_session` FOREIGN KEY (`session_id`)     REFERENCES `interview_session` (`id`) ON DELETE CASCADE;
ALTER TABLE `interview_answer`        ADD CONSTRAINT `fk_answer_question`  FOREIGN KEY (`question_id`)    REFERENCES `interview_question` (`id`);
ALTER TABLE `answer_filler_word`      ADD CONSTRAINT `fk_filler_answer`    FOREIGN KEY (`answer_id`)      REFERENCES `interview_answer` (`id`) ON DELETE CASCADE;
ALTER TABLE `answer_annotation`       ADD CONSTRAINT `fk_annot_answer`     FOREIGN KEY (`answer_id`)      REFERENCES `interview_answer` (`id`) ON DELETE CASCADE;

ALTER TABLE `evaluation_report`       ADD CONSTRAINT `fk_report_session`   FOREIGN KEY (`session_id`)     REFERENCES `interview_session` (`id`);
ALTER TABLE `report_dimension_score`  ADD CONSTRAINT `fk_dim_report`       FOREIGN KEY (`report_id`)      REFERENCES `evaluation_report` (`id`) ON DELETE CASCADE;
ALTER TABLE `report_question_review`  ADD CONSTRAINT `fk_review_report`    FOREIGN KEY (`report_id`)      REFERENCES `evaluation_report` (`id`) ON DELETE CASCADE;
ALTER TABLE `report_match_item`       ADD CONSTRAINT `fk_match_report`     FOREIGN KEY (`report_id`)      REFERENCES `evaluation_report` (`id`) ON DELETE CASCADE;
ALTER TABLE `report_suggestion`       ADD CONSTRAINT `fk_sugg_report`      FOREIGN KEY (`report_id`)      REFERENCES `evaluation_report` (`id`) ON DELETE CASCADE;
ALTER TABLE `answer_reference`        ADD CONSTRAINT `fk_ref_answer`       FOREIGN KEY (`answer_id`)      REFERENCES `interview_answer` (`id`);

ALTER TABLE `capability_snapshot`     ADD CONSTRAINT `fk_snap_user`        FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `capability_snapshot`     ADD CONSTRAINT `fk_snap_session`     FOREIGN KEY (`session_id`)     REFERENCES `interview_session` (`id`);
ALTER TABLE `export_task`             ADD CONSTRAINT `fk_export_user`      FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `user_message`            ADD CONSTRAINT `fk_msg_user`         FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);
ALTER TABLE `data_deletion_task`      ADD CONSTRAINT `fk_del_user`         FOREIGN KEY (`user_id`)        REFERENCES `user` (`id`);

SET FOREIGN_KEY_CHECKS = 1;
