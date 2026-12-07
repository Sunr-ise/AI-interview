import sys, asyncio, glob
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'C:\Users\HASEE\WorkBuddy\1.1.1\backend')
from pypdf import PdfReader
from app.adapters.llm.mock import MockLLM

BASE = r'C:\Users\HASEE\WorkBuddy\1.1.1\backend\uploads\resume'


async def main():
    llm = MockLLM()
    files = sorted(glob.glob(BASE + r'\*.pdf'))
    print('测试简历数:', len(files))
    ok = 0
    for f in files:
        try:
            r = PdfReader(f)
            text = '\n'.join(p.extract_text() or '' for p in r.pages)[:8000]
        except Exception as e:
            print('PDF读取失败', f[-12:], e)
            continue
        parsed = await llm.parse_resume(text)
        has = bool(parsed.skill or parsed.project or parsed.experience or parsed.education)
        if has:
            ok += 1
        print('=' * 70)
        print('文件 %s | 文本 %d 字 | 抽到结构: %s' % (f[-12:], len(text), '是' if has else '否'))
        if parsed.project:
            for p in parsed.project[:3]:
                print('  [项目] %s | 角色=%s | 技术=%s' % (p.project_name[:28], p.role_name, p.tech_stack))
                print('         指标=%s' % (p.result_metric or '-'))
                print('         贡献=%s' % ((p.my_contribution or '-')[:60]))
        if parsed.experience:
            for e in parsed.experience[:2]:
                print('  [经历] %s | 职位=%s' % (e.company_name[:28], e.position_name))
        if parsed.skill:
            print('  [技能] %s' % ', '.join(s.skill_name for s in parsed.skill[:10]))
        if parsed.education:
            ed = parsed.education[0]
            print('  [教育] %s | %s | %s' % (ed.school_name, ed.major_name, ed.degree))
    print()
    print('成功抽出结构的简历: %d / %d' % (ok, len(files)))


asyncio.run(main())
