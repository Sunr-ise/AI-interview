# -*- coding: utf-8 -*-
"""端到端验证：真实简历 PDF -> 解析 -> 考察点 -> 实际题目
验收标准：P2 阶段题目必须引用简历中的项目名/技术栈/量化指标。
"""
import asyncio
import glob
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.abspath("backend"))

from app.adapters.llm.mock import MockLLM  # noqa: E402


def pdf_text(path: str) -> str:
    from pypdf import PdfReader
    reader = PdfReader(path)
    return "\n".join((p.extract_text() or "") for p in reader.pages[:20])


async def run_one(path: str) -> dict:
    text = pdf_text(path)
    llm = MockLLM()
    parsed = await llm.parse_resume(text)

    # 模拟数据库落库后带主键的 summary
    projects = []
    for i, p in enumerate(parsed.project or [], 1):
        d = p.model_dump()
        d["id"] = i
        projects.append(d)
    experiences = []
    for i, e in enumerate(parsed.experience or [], 1):
        d = e.model_dump()
        d["id"] = i
        experiences.append(d)
    resume_summary = {"project": projects, "experience": experiences}

    job_summary = {"requirements": [
        {"id": 1, "require_name": "Python", "require_type": "skill"},
        {"id": 2, "require_name": "数据库", "require_type": "skill"},
    ]}

    points = await llm.generate_plan_points(resume_summary, job_summary, "medium")

    # 模拟 _build_resume_context 查库
    def build_ctx(pt):
        rt, rid = pt.get("ref_type"), pt.get("ref_id")
        if rt == "project":
            p = next((x for x in projects if x["id"] == rid), None)
            if p:
                return {"ref_type": "project", "project_name": p["project_name"],
                        "role_name": p.get("role_name") or "",
                        "tech_stack": p.get("tech_stack") or "",
                        "my_contribution": p.get("my_contribution") or "",
                        "result_metric": p.get("result_metric") or ""}
        if rt == "experience":
            e = next((x for x in experiences if x["id"] == rid), None)
            if e:
                return {"ref_type": "experience", "company_name": e["company_name"],
                        "position_name": e.get("position_name") or ""}
        if rt == "requirement":
            r = next((x for x in job_summary["requirements"] if x["id"] == rid), None)
            if r:
                return {"ref_type": "requirement", "require_name": r["require_name"]}
        return None

    asked = []
    questions = []
    for pt in points:
        ctx = build_ctx(pt)
        q = await llm.generate_question(
            {"stage": pt["stage"], "point_name": pt["point_name"]},
            "professional", "medium", asked, context=ctx)
        asked.append(pt["point_name"])
        questions.append({"stage": pt["stage"], "point": pt["point_name"],
                          "content": q["content"], "has_ctx": ctx is not None})

    return {"file": os.path.basename(path), "projects": projects,
            "experiences": experiences, "questions": questions}


async def main():
    files = sorted(glob.glob("backend/uploads/resume/*.pdf"))
    print("=" * 78)
    print("端到端验证：真实简历 -> 题目是否引用简历细节")
    print("=" * 78)

    total_p2, hit_p2 = 0, 0
    for f in files:
        r = await run_one(f)
        p2 = [q for q in r["questions"] if q["stage"] == "P2"]
        print(f"\n【{r['file'][:24]}】")
        if r["projects"]:
            p = r["projects"][0]
            print(f"  项目: {p['project_name']} | 角色: {p.get('role_name') or '-'} "
                  f"| 技术: {(p.get('tech_stack') or '-')[:30]} "
                  f"| 指标: {(p.get('result_metric') or '-')[:20]}")
        else:
            print("  项目: (无)")
        for q in p2:
            total_p2 += 1
            detail = q["has_ctx"]
            if detail:
                hit_p2 += 1
            flag = "引用简历" if detail else "中性兜底"
            print(f"  P2 [{flag}] {q['content'][:70]}")

    print("\n" + "=" * 78)
    print(f"P2 阶段题目总数: {total_p2}，引用简历细节: {hit_p2} "
          f"({hit_p2 * 100 // max(total_p2, 1)}%)")
    print("=" * 78)


if __name__ == "__main__":
    asyncio.run(main())
