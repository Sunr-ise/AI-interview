# -*- coding: utf-8 -*-
"""把逐页讲稿写入 PPT 的演讲者备注（NotesSlide）。总字数约 990 字，配合 60 秒演示 ≈ 5 分钟。"""
from pptx import Presentation
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls

PPTX = r"C:\Users\HASEE\WorkBuddy\1.1.1\AI模拟面试助手答辩\AI模拟面试助手答辩.pptx"

SCRIPTS = {
    1: """各位老师好，我是[姓名]，我的题目是《AI 模拟面试助手：设计与实现》，从需求、数据库到前后端和算法全部独立完成。

下面用五分钟汇报设计思路与关键实现。""",

    2: """先说为什么做这个。面试是唯一没有标准答案、却决定结果的考试，但大多数人上场前没完整练过一次。

三个痛点：真实机会少、试错成本高；找人模拟难协调，没法反复练；现有工具多是静态题库，不会追问也不看简历。

所以目标很明确：能追问、针对简历提问、给出可执行反馈。""",

    3: """这是完整流程，六步：注册、上传简历、配置岗位、语音面试、评估报告、针对薄弱项再练一场。

面试分五个阶段，从自我介绍、项目深挖、技能考察到行为抗压和反问，复刻真实面试结构。

技术是 FastAPI 加 MySQL、Vue 3 加 TypeScript，AI 能力我单独抽了一层适配层，共十个业务模块。""",

    4: """这页讲一个取舍。真实模型有成本、有延迟，还会限流，调用写死在业务代码里，换模型就要全量返工。

所以我用协议把能力抽象出来，业务层只依赖协议。目前跑的是我实现的离线版本，保证链路随时可演示；接真实模型只改一行配置，业务代码零改动。""",

    5: """第一个重点，编排引擎。整场面试只有一个状态推进入口，所有变化都走这一个函数，这样我才敢往上叠复杂规则。

一次作答进来有四步：落库、脱敏、模型决策、按结果路由，动作分追问、下一题、下一阶段、结束四类。

三重保护：题目去重、单题最多追问两轮、三十分钟强制收尾。""",

    6: """第二个重点，也是我最想讲的一段。

最早追问从固定列表随机抽，不管你答什么都问"能具体说说吗"，看着有追问，其实答非所问。

改法是规则触发加内容构造：答得太短就结合考察点追问例子；提到技术词比如 Redis 就针对它深挖；只说"我们"就追问个人贡献；没有数字就追问量化结果。

改前是"能具体说说吗"，改后是"你刚才提到了 Redis，能讲讲在项目里怎么用的"。用户能感知的不是模型多聪明，而是题目有没有问到他自己。""",

    7: """开发中遇到三个问题：追问答非所问，靠刚才的算法解决；追问提示前端一直不显示，排查发现动作字段被写死，功能等于白做；题目和简历脱节，改成把简历细节注入出题上下文。

共同点是不报错、看着能用，只有完整走一遍才暴露，所以我把端到端走查做成固定动作，二十六项断言全部通过。

遗留一点：简历结构化不完整时题目会回落兜底，下一步解决。""",

    8: """接下来用准备好的账号做现场演示，约一分钟：登录上传简历、语音作答一题、故意答得很短看追问是否接得住、结束看报告并针对薄弱项再开一场。

（演示后）下一步我打算接入真实模型，并补上简历解析的结构化能力。感谢各位老师，请批评指正。""",
}


def ensure_notes_text_frame(notes_slide, idx):
    tf = notes_slide.notes_text_frame
    if tf is not None:
        return tf
    sp_xml = (
        '<p:sp %s>'
        '<p:nvSpPr>'
        '<p:cNvPr id="%d" name="Notes Placeholder"/>'
        '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr>'
        '</p:nvSpPr>'
        '<p:spPr/>'
        '<p:txBody><a:bodyPr/><a:lstStyle/>'
        '<a:p><a:endParaRPr lang="zh-CN"/></a:p>'
        '</p:txBody>'
        '</p:sp>'
    ) % (nsdecls('p', 'a'), 100 + idx)
    notes_slide.shapes._spTree.append(parse_xml(sp_xml))
    return notes_slide.notes_text_frame


def main():
    prs = Presentation(PPTX)
    if len(prs.slides) != 8:
        raise SystemExit("页数异常: %d" % len(prs.slides))
    for i, slide in enumerate(prs.slides, 1):
        tf = ensure_notes_text_frame(slide.notes_slide, i)
        tf.word_wrap = True
        tf.text = SCRIPTS[i]
    prs.save(PPTX)

    prs2 = Presentation(PPTX)
    total = 0
    for i, s in enumerate(prs2.slides, 1):
        txt = s.notes_slide.notes_text_frame.text if s.notes_slide.notes_text_frame else ""
        total += len(txt)
        print(i, "页备注", len(txt), "字")
    print("讲稿合计:", total, "字 | 讲解约 %.1f 分钟 | 加 60 秒演示约 %.1f 分钟"
          % (total / 250.0, total / 250.0 + 1.0))


if __name__ == "__main__":
    main()
