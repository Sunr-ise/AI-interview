# 模拟面试AI助手 - 实施计划

## 目标
基于现有需求文档/schema.sql/init_data.sql/test_flow.sql/index.html 原型，生成可运行的完整项目。前端 Vue3+Antd，后端 FastAPI，数据库 MySQL（直接用现有 SQL 灌注），AI 用 Mock 适配层，认证用手机号+密码+dev 验证码 1234，文件本地存储。

## 结构
```
backend/   FastAPI（models/schemas/api/services/adapters/storage/tasks）
frontend/  Vue3+Vite+TS（router/layouts/stores/api/composables/views/components）
```

## 后端要点
- models 与 schema.sql 一一对应，按域分文件（user/membership/resume/job/interview/report/growth/content/system）
- 认证：phone AES+HMAC hash，bcrypt 密码，JWT；dev 验证码固定 1234
- AI 适配层：抽象协议 + MockLLM/MockASR/MockTTS，返回类型用 Pydantic 锁定（Mock 产 test_flow.sql 形状数据）；PII 脱敏管道
- 面试编排：POST /interview/next 唯一推进点，决策 follow_up/next_question/next_stage/finish；阶段流转/追问规则/去重/题库兜底/30分钟超时
- 报告生成：BackgroundTasks 异步链（七步：特征汇总→逐题评分→维度聚合→匹配→范例→建议→快照），Mock 下 <5s
- 脚本：init_db.py 执行 schema+init_data 并替换 admin bcrypt；seed_demo.py 把 test_flow 持久化为联调数据

## 前端要点
- 10 页镜像原型：工作台/简历/面试配置/面试进行中/报告/成长档案/内容中心/会员/设置/运营后台 + 登录
- 面试进行页三态机：asking(TTS 播题)→listening(录音+VAD)→thinking(等下一题)，空格打断，30 分钟倒计时
- 报告页 5 tab：能力总览(雷达图)/逐题回放(时间轴标注)/AI 范例/岗位匹配/改进清单
- composables：useAudioRecorder(getUserMedia+MediaRecorder+VAD+分片上传) useTTSPlayer(speechSynthesis 降级) useInterviewState(三态机) useEcharts

## 执行顺序
一次性生成全部模块，按依赖顺序：脚手架→DB 灌注→后端 models+auth→adapters+orchestration+report→前端 layout+login→各页面。语音链路先用文字作答降级跑通，再接录音。

## 验证
test_flow.sql 8 步全 OK 且评分加权和=总分；seed_demo 后前端报告页六维雷达/逐题回放/范例/匹配/建议全渲染；核心闭环注册→简历→面试→报告→成长档案无阻断。
