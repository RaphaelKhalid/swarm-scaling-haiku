"""Builds private/reading-sheet.html: 30 model-graded answers to check by hand. No network.

The page holds benchmark text, so private/ is git-ignored and must never be published.
The grader's verdict stays hidden until a choice is made.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import browse as B  # noqa: E402

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Reading sheet: 30 graded answers</title>
<style>:root{color-scheme:light dark}body{font:16px/1.5 system-ui;max-width:760px;margin:0 auto;padding:20px 16px 120px}
article{border:1px solid #8886;border-radius:10px;padding:16px;margin:16px 0}small{opacity:.7;display:block;margin-top:10px}
b{overflow-wrap:anywhere}button{font:inherit;padding:8px 18px;margin:12px 8px 0 0;border-radius:8px;border:1px solid #888;cursor:pointer}
button.on{background:#1a6b3c;color:#fff}footer{position:fixed;bottom:0;left:0;right:0;background:Canvas;border-top:1px solid #8886;padding:12px 16px;text-align:center}</style>
<h1>Same answer or not?</h1><p>Compare the model's answer with the reference. Pick one. The grader's verdict shows after you pick. This page is private: it holds benchmark text.</p>
<main></main><footer></footer>
<script>const D=__DATA__,K="reading-sheet-__SEED__";let P=JSON.parse(localStorage.getItem(K)||"{}");
const m=document.querySelector("main");
D.forEach((d,i)=>{const a=document.createElement("article");const add=(l,t,tag)=>{const s=document.createElement("small");s.textContent=l;const e=document.createElement(tag||"div");e.textContent=t;a.append(s,e)};
add((i+1)+" of "+D.length+" · question",d.q);add("Reference",d.gold,"b");add("Model's answer",d.ans,"b");
const y=document.createElement("button"),n=document.createElement("button"),v=document.createElement("small");y.textContent="Same";n.textContent="Not the same";
const draw=()=>{y.className=P[d.id]===true?"on":"";n.className=P[d.id]===false?"on":"";v.textContent=d.id in P?"Grader said: "+(d.ok?"same":"not the same")+(P[d.id]===d.ok?"":"  (you disagree)"):""};
const pick=x=>{P[d.id]=x;localStorage.setItem(K,JSON.stringify(P));draw();foot()};y.onclick=()=>pick(true);n.onclick=()=>pick(false);a.append(y,n,v);m.append(a);draw()});
function foot(){const k=D.filter(d=>d.id in P);document.querySelector("footer").textContent=k.length+" of "+D.length+" read · "+k.filter(d=>P[d.id]!==d.ok).length+" disagreements"}foot()</script>"""


def main(folder):
    rows = [json.loads(x) for x in (folder / "records.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    count = {}
    for r in rows:
        count[r["qid"]] = count.get(r["qid"], 0) + 1
    pool = sorted((r for r in rows if r["graded_by"] == "model" and count[r["qid"]] == 12), key=lambda r: r["id"])
    pick = random.Random(B.SEED).sample(pool, min(30, len(pool)))
    B.load_questions()
    data = [{"id": r["id"], "q": B.QUESTIONS[r["qid"]]["query"], "gold": B.QUESTIONS[r["qid"]]["answer"],
             "ans": r["answer"] or (r["final"] or "")[-800:], "ok": r["correct"]} for r in pick]
    out = ROOT / "private" / "reading-sheet.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(PAGE.replace("__SEED__", str(B.SEED)).replace("__DATA__", json.dumps(data).replace("</", "<\\/")), encoding="utf-8")
    print(f"{len(data)} answers sampled from {len(pool)}; grader said same on {sum(d['ok'] for d in data)}; wrote {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
