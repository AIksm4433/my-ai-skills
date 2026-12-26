"""Check this skill's six-field, explicitly timed Ref2VA drafts, not generated motion."""
import argparse
from pathlib import Path
import re

FIELDS = ("subject_definitions", "summary", "retention_analysis",
          "detailed_description", "overall_soundscape", "non_diegetic_music")


def nums(text, kind):
    return {int(i) for i in re.findall(r"<" + kind + r" (\d+)>", text)}


def check(text, seconds, pictures, shots, music=False):
    headers = list(re.finditer(r"(?m)^[ \t]*(" + "|".join(FIELDS) + r"):", text))
    if tuple(m[1] for m in headers) != FIELDS:
        return ["六栏缺失、重复或顺序有误"]
    sections = [text[m.end():headers[i+1].start() if i+1 < len(headers) else len(text)].strip()
                for i, m in enumerate(headers)]
    defs, _, keep, body, _, score = sections
    errors = [f"{k} 为空" for k, v in zip(FIELDS, sections) if not v]
    subjects = nums(defs, "Subject")
    if not subjects or subjects != nums(text, "Subject") or subjects != nums(keep, "Subject"):
        errors.append("主体定义、引用或保留列表不一致")
    pics = nums(text, "Picture")
    if not pics or min(pics) < 1 or max(pics) > pictures:
        errors.append("图片编号缺失或超出媒体架范围")
    expected = list(range(1, shots+1))
    ids = [int(n) for n in re.findall(r"\[Shot (\d+)\]", body)]
    if ids != expected:
        errors.append("正文镜号不连续或数量不符")
    if set(re.findall(r"\[Shot (\d+)\]", keep)) != set(map(str, expected)):
        errors.append("保留列表镜号与正文不符")
    if not re.search(r"\[Shot 1\]\s+At\b", body):
        body = body.replace("[Shot 1]", "[Shot 1] At 00:00.000,", 1)
    times = re.findall(r"\[Shot \d+\]\s+At (\d{2}):([0-5]\d)\.(\d{3})", body)
    ms = [60000*int(m)+1000*int(s)+int(x) for m, s, x in times]
    if len(ms) != shots or not ms or ms[0] or ms != sorted(set(ms)) or ms[-1] >= seconds*1000:
        errors.append("镜头须从 00:00.000 开始，时间递增且早于片尾")
    if not music and score != "N/A":
        errors.append("无配乐版末栏应为 N/A")
    return errors


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument("--seconds", required=True, type=float)
    p.add_argument("--pictures", required=True, type=int)
    p.add_argument("--shots", required=True, type=int)
    p.add_argument("--music", action="store_true", help="Allow a music description")
    a = p.parse_args()
    errors = check(a.path.read_text(encoding="utf-8-sig"), a.seconds, a.pictures, a.shots, a.music)
    if errors:
        raise SystemExit("\n".join(errors))
    print("六栏样稿格式通过。动作与成片另行检查。")
