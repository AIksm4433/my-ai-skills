#!/usr/bin/env python3
"""Structural lint for the director's intermediate plan. Not a video-quality judge."""
import argparse
import copy
import json
import re
import sys
from pathlib import Path

BASE = ["integrated_multimodal_description", "overall_soundscape", "non_diegetic_music"]
REF = ["subject_definitions", "summary", "retention_analysis", "detailed_description",
       "overall_soundscape", "non_diegetic_music"]
FIELDS = set(BASE + REF)
MODES = {"T2VA", "I2VA", "FL2VA", "L2VA", "Ref2VA"}
RE_FOCAL = re.compile(r"(?i)(?<![\w.])\d+(?:\.\d+)?\s*(?:mm\b|毫米)|[零一二三四五六七八九十百两]+毫米(?:镜头|焦距)|(?:焦距|镜头)\s*[零一二三四五六七八九十百两]+毫米")
FOCAL_CONTEXT = re.compile(r"(?i)(?:lens|focal length|镜头|焦距)\s*[:：]?\s*\d+(?:\.\d+)?\s*(?:mm\b|毫米)|(?<![\w.])\d+(?:\.\d+)?\s*(?:mm\b|毫米)\s*(?:lens|focal length|镜头|焦距)")
LABEL = re.compile(r"<((?:Subject|Picture|Video|Audio) [1-9]\d*)>")
DEFINITION = re.compile(r"^\s*<((?:Subject|Picture|Video|Audio) [1-9]\d*)>\s+(?:is|are)\b", re.M)
CHINESE = re.compile(r"[\u3400-\u9fff]")
DIALOG = re.compile(r"<d>\s*\[[^\]]+\]\s*(.*?)</d>", re.S)
SHOT = re.compile(r"\[Shot ([1-9]\d*)\](?:\s+At (\d{2}):(\d{2})\.(\d{3}),)?")
CN_SHOT = re.compile(r"(?m)^\s*(?:\*\*)?镜头\s*([1-9]\d*)\b")
SHOT_FIELDS = ("purpose","start_frame_cn","camera_cn","action_cn","end_frame_cn","light_cn","sound_cn")
SEAMS = {"new_scene","continuous","reframed","time_jump"}


def lint(project):
    errors, warnings = [], []
    def fail(where, issue): errors.append(f"{where}: {issue}")
    def warn(where, issue): warnings.append(f"{where}: {issue}")
    def nonempty(x): return isinstance(x, str) and bool(x.strip())
    def integer(x): return isinstance(x, int) and not isinstance(x, bool)
    def norm(x): return re.sub(r"</?(?:scenetrans|cutoff)>", "", x).strip()
    def continuity(prev, nxt, where):
        if not isinstance(prev, dict) or not isinstance(nxt, dict): return
        for k in prev.keys() & nxt.keys():
            if prev[k] != nxt[k]:
                fail(where, f"state discontinuity for {k}: {prev[k]!r} -> {nxt[k]!r}")
        if prev.keys() != nxt.keys(): warn(where, "state keys differ; inspect missing continuity entries")
    if not isinstance(project, dict):
        return ["project must be a JSON object"], []
    if not nonempty(project.get("model")): fail("project","model required")
    if not isinstance(project.get("aspect"), str) or not re.fullmatch(r"[1-9]\d*:[1-9]\d*",project["aspect"]):
        fail("project","aspect must be explicit, e.g. 16:9")
    integrated = project.get("prompt_format")=="integrated-v4"
    segments = project.get("segments")
    if not isinstance(segments,list) or not segments: return errors+["segments must be a nonempty list"],warnings
    all_ids, previous = set(), None
    for seg in segments:
        if not isinstance(seg,dict):
            fail("segment","expected object"); continue
        sid = seg.get("id")
        where = str(sid)
        if not nonempty(sid) or sid in all_ids: fail(where,"missing/duplicate segment ID")
        elif isinstance(sid,str): all_ids.add(sid)
        if seg.get("seam") not in SEAMS: fail(where,"unknown/missing seam")
        if not nonempty(seg.get("scene_id")): fail(where,"scene_id required")
        mode, duration = seg.get("mode"), seg.get("duration_ms")
        if mode not in MODES: fail(where,"unknown H3 mode")
        if not integer(duration) or duration <= 0:
            fail(where,"duration_ms must be a positive integer"); continue
        if not 4000 <= duration <= 15000:
            if nonempty(seg.get("duration_override_reason")): warn(where,"duration outside 4–15s; independently verify supported workflow")
            else: fail(where,"duration outside default 4–15s, missing verified override rationale")
        refs = seg.get("refs",[])
        if not isinstance(refs,list): fail(where,"refs must be a list"); refs=[]
        labelset, counters = set(), {"Picture":0,"Video":0,"Audio":0}
        for ref in refs:
            if not isinstance(ref,dict): fail(where,"reference must be an object"); continue
            label=ref.get("label")
            if not isinstance(label,str) or not re.fullmatch(r"(Picture|Video|Audio) [1-9]\d*",label):
                fail(where,"bad reference label"); continue
            typ, n = label.split(" "); counters[typ]+=1
            if label in labelset or int(n)!=counters[typ]: fail(where,"reference indices duplicate or not sequential per type")
            labelset.add(label)
            if not all(nonempty(ref.get(k)) for k in ("asset_id","role","file")): fail(where,f"{label}: missing asset_id/role/file")
            if ref.get("status") not in {"supplied","planned"}: fail(where,f"{label}: status must be supplied or planned")
            elif ref["status"]=="planned": warn(where,f"{label}: pending reference image/audio/video")
        expected = {"T2VA":0,"I2VA":1,"FL2VA":2,"L2VA":1}
        if mode in expected and (len(refs)!=expected[mode] or counters["Picture"]!=expected[mode]):
            fail(where,f"{mode} requires {expected[mode]} picture reference(s), not other refs")
        if mode=="Ref2VA" and not refs: fail(where,"Ref2VA requires at least one reference (can be planned)")
        shots=seg.get("shots")
        if not isinstance(shots,list) or not shots: fail(where,"shots missing"); continue
        starts, cursor, spoken, speakers, last_state = [], 0, [], {}, None
        for idx,shot in enumerate(shots,1):
            if not isinstance(shot,dict): fail(where,"shot must be object"); continue
            sw=f"{where}/shot{idx}"
            id_=shot.get("id")
            if not nonempty(id_) or id_ in all_ids: fail(sw,"missing/duplicate shot ID")
            elif isinstance(id_,str): all_ids.add(id_)
            a,b=shot.get("start_ms"),shot.get("end_ms")
            starts.append(a)
            if not integer(a) or not integer(b) or a != cursor or b <= a or b>duration:
                fail(sw,f"invalid timeline, expected start {cursor}ms, end within duration")
            if integer(b): cursor=b
            for key in SHOT_FIELDS + (("scale_cn","angle_cn") if integrated else ()):
                if not nonempty(shot.get(key)) or not CHINESE.search(shot[key]): fail(sw,f"{key}: concrete Chinese description required")
                elif RE_FOCAL.search(shot[key]):
                    if key=="camera_cn" or FOCAL_CONTEXT.search(shot[key]) or "焦距" in shot[key]: fail(sw,f"{key}: numerical mm/focal-length language forbidden")
                    else: warn(sw,f"{key}: check mm unit is a physical size, not camera focal length")
            before,after,changes=shot.get("state_before"),shot.get("state_after"),shot.get("changes")
            if not all(isinstance(s,dict) for s in (before,after,changes)):
                fail(sw,"state_before/state_after/changes must be objects")
            else:
                if before.keys()!=after.keys(): fail(sw,"before/after state keys must match")
                for k in before.keys() & after.keys():
                    if before[k]!=after[k] and not nonempty(changes.get(k)): fail(sw,f"unexplained state change: {k}")
                if changes.keys()-after.keys(): fail(sw,"changes includes untracked state key")
                if last_state is not None: continuity(last_state,before,sw)
                last_state=after
            lines=shot.get("dialogue",[])
            if not isinstance(lines,list): fail(sw,"dialogue must be a list");lines=[]
            texts=[]
            speech=0
            for line in lines:
                if not isinstance(line,dict): fail(sw,"dialogue entry must be object");continue
                if not nonempty(line.get("speaker")) or not nonempty(line.get("text")):
                    fail(sw,"dialogue speaker/text required");continue
                if line.get("track") not in {"h3","post"} or not isinstance(line.get("voiceover"),bool):
                    fail(sw,"dialogue track must be h3/post and voiceover boolean");continue
                if line["track"]=="h3":
                    if line["speaker"] not in speakers: speakers[line["speaker"]]=len(speakers)+1
                    texts.append((line["text"],speakers[line["speaker"]],line["voiceover"]))
                if "speech_ms" in line:
                    if not integer(line["speech_ms"]) or line["speech_ms"]<0: fail(sw,"speech_ms must be a nonnegative integer")
                    else: speech+=line["speech_ms"]
                elif CHINESE.search(line["text"]): speech+=250*len(CHINESE.findall(line["text"]))
            if integer(a) and integer(b) and speech > b-a:
                warn(sw,"estimated/measured dialogue longer than shot; adjust timing or voiceover plan")
            spoken.append(texts)
        if cursor!=duration: fail(where,"shots do not cover declared duration")
        for i in range(2,len(shots)):
            triple=shots[i-2:i+1]
            if all(isinstance(x,dict) for x in triple) and len(set(str(x.get("camera_cn")) for x in triple))==1:
                warn(where,f"shots {i-1}–{i+1} repeat the exact camera instruction; confirm purposeful staging")
        first = shots[0] if isinstance(shots[0],dict) else {}
        if previous and seg.get("seam") in {"continuous","reframed"}:
            if previous[0]!=seg.get("scene_id"): fail(where,"continuous/reframed seam changes scene")
            continuity(previous[1],first.get("state_before"),where+"/seam")
        previous=(seg.get("scene_id"),last_state)
        cn,en=seg.get("prompt_cn"),seg.get("prompt_en")
        if not nonempty(cn) or not CHINESE.search(cn): fail(where,"complete Chinese prompt required");cn=""
        if not nonempty(en): fail(where,"official English prompt required");continue
        for lang,s in (("Chinese",cn),("English",en)):
            # Words like 03mm are ambiguous; apply only to prompt descriptions, not reference paths.
            s_no_dialogue=DIALOG.sub("",s)
            if RE_FOCAL.search(s_no_dialogue):
                if FOCAL_CONTEXT.search(s_no_dialogue): fail(where,f"{lang} prompt contains numerical focal-length language")
                else: warn(where,f"{lang} prompt contains mm units; confirm they are physical dimensions, not focal length")
        cmarks=list(CN_SHOT.finditer(cn))
        if [int(x.group(1)) for x in cmarks]!=list(range(1,len(shots)+1)):
            fail(where,"Chinese prompt must have sequential line-leading 镜头1, 镜头2 ... matching shots")
        else:
            for idx,(match,shot) in enumerate(zip(cmarks,shots)):
                if not isinstance(shot,dict): continue
                block=cn[match.end(): cmarks[idx+1].start() if idx+1<len(cmarks) else len(cn)]
                header=block.split("\n",1)[0]
                timed=re.search(r"(\d{1,2}:\d{2}\.\d{3}|\d+(?:\.\d+)?)\s*(?:s|秒)?\s*[-–—~～至→]\s*(\d{1,2}:\d{2}\.\d{3}|\d+(?:\.\d+)?)",header)
                def to_ms(x):
                    if ":" in x:
                        a,b=x.split(":")
                        return int(a)*60000+round(float(b)*1000)
                    return round(float(x)*1000)
                if not timed: warn(where,f"Chinese shot {idx+1} header time range not machine-readable; verify manually")
                elif [to_ms(t) for t in timed.groups()]!=[shot.get("start_ms"),shot.get("end_ms")]:
                    fail(where,f"Chinese shot {idx+1} time range mismatch")
                if integrated:
                    # V4 human-facing format: verify the three labels in order,
                    # not the aesthetic quality or actual camera movement.
                    fmt=re.search(r"(?m)^景别[：:]\s*([^\n]+)\n\s*拍摄角度[：:]\s*([^\n]+)\n\s*运镜及提示词[：:]\s*(\S[\s\S]*)",block)
                    if not fmt or not CHINESE.search(fmt.group(3)):
                        fail(where,f"Chinese shot {idx+1} missing integrated-v4 labels or body")
                    elif fmt.group(1).strip()!=str(shot.get("scale_cn","")).strip() or fmt.group(2).strip()!=str(shot.get("angle_cn","")).strip():
                        fail(where,f"Chinese shot {idx+1} integrated-v4 framing/angle mismatch")
                for line in shot.get("dialogue",[]) if isinstance(shot.get("dialogue",[]),list) else []:
                    if isinstance(line,dict) and nonempty(line.get("text")) and line["text"] not in block:
                        fail(where,f"Chinese shot {idx+1} missing original dialogue")
        # Official English body may contain original visible text quoted or original speech.
        cleaned=DIALOG.sub("",en)
        cleaned=re.sub(r'"[^"\n]*"','',cleaned)
        if CHINESE.search(cleaned): fail(where,"English prompt contains unquoted Chinese outside <d> dialogue")
        fieldpat=re.compile(r"(?m)^\s*("+"|".join(sorted(FIELDS))+r"):\s*")
        fields=list(fieldpat.finditer(en))
        want=REF if mode=="Ref2VA" else BASE
        if [m.group(1) for m in fields]!=want:
            fail(where,"incorrect H3 fields or order");continue
        values={m.group(1):en[m.end():fields[i+1].start() if i+1<len(fields) else len(en)].strip()
                for i,m in enumerate(fields)}
        if any(not v for v in values.values()): fail(where,"empty H3 field")
        pre=en[:fields[0].start()].strip()
        if mode in {"T2VA","Ref2VA"} and pre: fail(where,"unexpected header before H3 fields")
        if mode=="I2VA":
            expected_line="For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced."
            if pre!=expected_line: fail(where,"I2VA first-frame alignment line mismatch")
        if mode in {"FL2VA","L2VA"}:
            last=len(shots)
            sec=f"{duration/1000:.2f}"
            if mode=="FL2VA":
                expected_line=f"How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from [Shot {last}]) aligns with the {sec}-second mark of the target video."
            else:
                expected_line=f"How the reference pictures align with the target video — <Picture 1> (from [Shot {last}]) aligns with the {sec}-second mark of the target video."
            if pre!=expected_line: fail(where,f"{mode} alignment line mismatch")
        if mode=="Ref2VA":
            defs=values["subject_definitions"]
            defined=DEFINITION.findall(defs)
            defined_set=set(defined)
            if not defined or len(defined_set)!=len(defined): fail(where,"missing or duplicate reference definitions")
            if not re.match(r"^\[[^]]+\]",values["summary"]): fail(where,"missing task-type prefix in summary")
            for label in defined:
                if not re.search(r"(?m)^\s*<"+re.escape(label)+r">",values["retention_analysis"]):
                    fail(where,f"retention_analysis missing {label}")
                elif not re.search(r"(?m)^\s*<"+re.escape(label)+r">[^\n]*:\s*(?:fully_preserved|partially_preserved|attribute_transfer|weak_reference|fully_copy|partially_copy|reference)\b",values["retention_analysis"]):
                    fail(where,f"retention_analysis missing recognized relationship for {label}")
            for label in labelset:
                if label not in LABEL.findall(defs): fail(where,f"declared ref unused in subject_definitions: {label}")
            for label in LABEL.findall(en):
                if label.startswith("Subject "):
                    if label not in defined_set: fail(where,f"undefined subject: {label}")
                elif label not in labelset: fail(where,f"undeclared asset slot: {label}")
                elif label not in LABEL.findall(defs): fail(where,f"asset slot not defined: {label}")
            body=values["detailed_description"]
        else:
            body=values["integrated_multimodal_description"]
            for label in LABEL.findall(en):
                if label.startswith("Subject ") or label not in labelset: fail(where,f"undeclared/unsupported base label: {label}")
        markers=list(SHOT.finditer(body))
        if len(markers)!=len(shots) or [int(m.group(1)) for m in markers]!=list(range(1,len(shots)+1)):
            fail(where,"English prompt shot sequence differs from director plan");continue
        for idx,m in enumerate(markers):
            if idx==0 and m.group(2) is not None: fail(where,"first H3 shot must not be timestamped")
            if idx>0:
                if m.group(2) is None: fail(where,f"shot {idx+1} missing exact cut time")
                else:
                    mm,ss,ms=map(int,m.groups()[1:])
                    if ss>=60 or (mm*60+ss)*1000+ms!=starts[idx]: fail(where,f"shot {idx+1} timestamp mismatch")
            block=body[m.end():markers[idx+1].start() if idx+1<len(markers) else len(body)]
            actual=[norm(d.group(1)) for d in DIALOG.finditer(block)]
            lines=spoken[idx] if idx<len(spoken) else []
            if actual!=[norm(x[0]) for x in lines]: fail(where,f"shot {idx+1} English dialogue differs from planned H3 dialogue")
            last=0
            for d,line in zip(DIALOG.finditer(block),lines):
                prefix=block[last:d.start()]
                found=re.findall(r"\(S([1-9]\d*)\)",prefix)
                if not found or int(found[-1])!=line[1]: fail(where,f"shot {idx+1} missing/wrong H3 speaker ID")
                if line[2] and "says in an off-screen voiceover" not in prefix: fail(where,f"shot {idx+1} voiceover phrase missing")
                last=d.end()
            if "<d>" in block and block.count("<d>")!=block.count("</d>"): fail(where,f"shot {idx+1} malformed dialogue tags")
    return list(dict.fromkeys(errors)),list(dict.fromkeys(warnings))


def selftest():
    s1={
        "id":"E01-01-f1","start_ms":0,"end_ms":3100,"purpose":"揭示线索",
        "start_frame_cn":"桌上圆灯亮着，维修员的手停在开关边。",
        "camera_cn":"侧向平移，露出指示盘上最后一个亮灯。",
        "action_cn":"维修员按下开关，圆灯熄灭。",
        "end_frame_cn":"圆灯已熄灭，手仍贴在开关上。",
        "light_cn":"蓝光被关闭，桌面仅剩窗光。","sound_cn":"开关咔哒一声。",
        "state_before":{"P01":"lit"},"state_after":{"P01":"dark"},"changes":{"P01":"按下开关"},
        "dialogue":[]}
    s2={**s1,"id":"E01-01-f2","start_ms":3100,"end_ms":8000,"purpose":"听见反应",
        "start_frame_cn":"圆灯熄灭，维修员看向门口。",
        "camera_cn":"硬切到门边侧面，稳定取景。",
        "action_cn":"她松开手，抬头呼出一口气。",
        "end_frame_cn":"维修员看向暗门，圆灯保持熄灭。",
        "light_cn":"窗光落在脸颊。","sound_cn":"门外水滴声。",
        "state_before":{"P01":"dark"},"state_after":{"P01":"dark"},"changes":{},
        "dialogue":[{"speaker":"C01","text":"不对。","track":"h3","voiceover":True}]}
    b={"model":"MiniMax H3","aspect":"16:9","segments":[{
        "id":"E01-01","mode":"Ref2VA","duration_ms":8000,"seam":"new_scene","scene_id":"S01",
        "refs":[{"label":"Picture 1","asset_id":"C01","role":"identity","status":"supplied","file":"C01.png"}],
        "shots":[s1,s2],
        "prompt_cn":"镜头1 0–3.1秒：桌上圆灯亮着，维修员的手按下开关，灯熄灭，镜头侧移。蓝光消失，开关轻响。\n镜头2 3.1–8秒：切至门边，她松手看向暗门，窗光落在脸颊。画外心声：不对。窗外滴水。灯保持熄灭。",
        "prompt_en":"""subject_definitions:
<Subject 1> is the repair worker in <Picture 1>, wearing a gray jacket.
summary:
[reference generation] <Subject 1> switches off a lamp and turns toward the door.
retention_analysis:
<Subject 1> (appears in [Shot 1], [Shot 2]): fully_preserved - identity and jacket.
detailed_description:
Live-action in a dim workshop.
[Shot 1] <Subject 1> presses the switch beside the lamp as the camera shifts sideways. It clicks dark; window light remains.
[Shot 2] At 00:03.100, the camera cuts to a static view near the door as <Subject 1> releases the switch and looks up. <Subject 1> (S1) says in an off-screen voiceover: <d>[Chinese] 不对。</d> while her lips remain closed. The lamp stays dark.
overall_soundscape:
A switch clicks once, then drops of water sound beyond the door.
non_diegetic_music:
N/A"""}]}
    def modify(fun):
        c=copy.deepcopy(b);fun(c["segments"][0]);return c
    tests=[("valid Ref2VA", b, None),
      ("focal length",modify(lambda x:x["shots"][0].update(camera_cn="用 35mm 镜头")), "focal"),
      ("time gap",modify(lambda x:x["shots"][1].update(start_ms=3200)), "timeline"),
      ("wrong cut",modify(lambda x:x.update(prompt_en=x["prompt_en"].replace("03.100","03.200"))),"timestamp"),
      ("undeclared picture",modify(lambda x:x.update(prompt_en=x["prompt_en"].replace("<Picture 1>","<Picture 2>"))),"undeclared"),
      ("wrong fields",modify(lambda x:x.update(prompt_en=x["prompt_en"].replace("retention_analysis:","retention:"))),"fields"),
      ("dialogue omission",modify(lambda x:x.update(prompt_en=x["prompt_en"].replace("不对。","好。"))),"dialogue"),
      ("Chinese missing",modify(lambda x:x.update(prompt_cn="镜头1：按下开关。\n镜头2：抬头。")),"original dialogue"),
      ("state jump",modify(lambda x:x["shots"][1]["state_before"].update(P01="lit")),"discontinuity"),
      ("unexplained state",modify(lambda x:x["shots"][0].update(changes={})),"unexplained"),
      ("wrong speaker",modify(lambda x:x.update(prompt_en=x["prompt_en"].replace("(S1)","(S3)"))),"speaker ID"),
      ("language",modify(lambda x:x.update(prompt_en=x["prompt_en"].replace("Live-action","真人影视"))),"unquoted Chinese")]
    v4=copy.deepcopy(b)
    v4["prompt_format"]="integrated-v4"
    x=v4["segments"][0]
    for sh in x["shots"]:
        sh.update(scale_cn="中景",angle_cn="侧前方")
    x["prompt_cn"]=re.sub(r"(镜头\d+ [^\n]+?秒：)",r"\1\n景别：中景\n拍摄角度：侧前方\n运镜及提示词：",x["prompt_cn"])
    tests.append(("valid integrated V4 format",v4,None))
    missing=copy.deepcopy(v4)
    missing["segments"][0]["prompt_cn"]=missing["segments"][0]["prompt_cn"].replace("运镜及提示词：","其他：",1)
    tests.append(("missing integrated V4 heading",missing,"missing integrated-v4 labels"))
    mismatch=copy.deepcopy(v4)
    mismatch["segments"][0]["shots"][0]["angle_cn"]="背面"
    tests.append(("integrated V4 inconsistent angle",mismatch,"framing/angle mismatch"))
    # Base mode fixture from same shot plan; remove reference-format fields and labels.
    base=copy.deepcopy(b); s=base["segments"][0]
    s["mode"]="T2VA";s["refs"]=[]
    raw=s["prompt_en"].split("detailed_description:\n",1)[1].replace("<Subject 1>","the repair worker")
    s["prompt_en"]="integrated_multimodal_description: "+raw.replace("Live-action in a dim workshop.\n[Shot 1]","[Shot 1] Live-action in a dim workshop.")
    tests.append(("valid T2VA",base,None))
    i2=copy.deepcopy(base);s=i2["segments"][0];s["mode"]="I2VA";s["refs"]=[{"label":"Picture 1","asset_id":"F01","file":"F01.png","role":"first frame","status":"planned"}]
    s["prompt_en"]="For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n"+s["prompt_en"]
    tests.append(("valid I2VA with pending ref",i2,None))
    fl=copy.deepcopy(i2);s=fl["segments"][0];s["mode"]="FL2VA";s["refs"].append({"label":"Picture 2","asset_id":"F02","file":"F02.png","role":"last frame","status":"planned"})
    s["prompt_en"]="How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from [Shot 2]) aligns with the 8.00-second mark of the target video.\n\n"+s["prompt_en"].split("\n\n",1)[1]
    tests.append(("valid FL2VA",fl,None))
    l2=copy.deepcopy(fl);s=l2["segments"][0];s["mode"]="L2VA";s["refs"]=[{**s["refs"][1],"label":"Picture 1"}]
    s["prompt_en"]="How the reference pictures align with the target video — <Picture 1> (from [Shot 2]) aligns with the 8.00-second mark of the target video.\n\n"+s["prompt_en"].split("\n\n",1)[1]
    tests.append(("valid L2VA",l2,None))
    tests.append(("wrong Chinese time",modify(lambda x:x.update(prompt_cn=x["prompt_cn"].replace("0–3.1秒","0–3.2秒"))),"Chinese shot 1 time range"))
    tests.append(("bad retention marker",modify(lambda x:x.update(prompt_en=x["prompt_en"].replace("fully_preserved","maybe"))),"recognized relationship"))
    tests.append(("invalid missing reference",modify(lambda x:x.update(refs=[])),"requires at least one"))
    tests.append(("duplicate reference",modify(lambda x:x["refs"].append(copy.deepcopy(x["refs"][0]))),"reference indices"))
    tests.append(("underduration",modify(lambda x:x.update(duration_ms=3000)),"outside default"))
    bad_fl=copy.deepcopy(fl);bad_fl["segments"][0]["prompt_en"]=bad_fl["segments"][0]["prompt_en"].replace("8.00-second","7.00-second")
    tests.append(("wrong tail anchor",bad_fl,"alignment line"))
    seam=copy.deepcopy(b)
    next_segment=copy.deepcopy(seam["segments"][0])
    next_segment.update(id="E01-02",seam="continuous")
    for i,shot in enumerate(next_segment["shots"],1):shot["id"]=f"E01-02-f{i}"
    seam["segments"].append(next_segment)
    tests.append(("cross-segment state discontinuity",seam,"state discontinuity"))
    good_seam=copy.deepcopy(seam)
    good_seam["segments"][1]["seam"]="time_jump"
    tests.append(("explicit time jump",good_seam,None))
    passed=0
    for name,plan,expected in tests:
        errs,warns=lint(plan)
        ok=not errs if expected is None else any(expected in e for e in errs)
        print(("PASS" if ok else "FAIL"),name)
        if not ok: print("  ",errs,warns)
        passed+=ok
    print(f"{passed}/{len(tests)} tests passed (structural checks only)")
    return 0 if passed==len(tests) else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",nargs="?")
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test:return selftest()
    if not args.project:p.error("project JSON or --self-test required")
    try:
        plan=json.loads(Path(args.project).read_text(encoding="utf-8-sig"))
        errors,warnings=lint(plan)
    except (ValueError,OSError,TypeError,KeyError,IndexError,AttributeError) as exc:
        print(f"ERROR invalid input: {exc}",file=sys.stderr);return 2
    for item in errors: print("ERROR",item)
    for item in warnings: print("WARN ",item)
    print(f"{len(errors)} errors, {len(warnings)} warnings; structural check only")
    return 1 if errors else 0

if __name__=="__main__": sys.exit(main())
