# -*- coding: utf-8 -*-
"""自动判 30 题：问题 + 返回的答案 → 模型判「回答了吗」。
只用 kb 自己的 httpx，不 import fitloop 的 app（那会走 .pylibs 兜底，把依赖搅乱）。"""
import sys, json
sys.path.insert(0, "D:/project/fitloop-kb")
sys.stdout.reconfigure(encoding="utf-8")
import httpx
from kb.server import search
from kb.rewrite import _key

SYS = """判断这个答案是否真正回答了这个问题。
只输出 JSON：{"answered": true/false, "why":"不超过12字"}
- 答非所问（问"几个"答成"克"、问"几点"答成"占比"）→ false
- 相关但只回答了一部分 → true
- 明确说"没有依据" → false
"""
QS = [
 "一天得吃多少菜啊","水果一天能吃多少","牛奶一天喝多少合适","鸡蛋一天几个","盐一天别超多少",
 "炒菜放多少油","糖一天最多多少","米饭一顿吃多少","主食一天吃多少","粗粮吃多少",
 "坚果能抓一把吗","豆浆一天喝多少","肉一天吃多少","鱼一周吃几次","红肉吃多了好不好",
 "一周得动弹多久","每天走多少步","运动完要不要多喝水","一天喝几杯水","隔夜水能喝吗",
 "减脂期蛋白质吃多少","减重一周掉多少斤算正常","不吃晚饭能减肥吗","空腹跑步行不行",
 "晚上几点后别吃东西","喝咖啡有影响吗","糖尿病能吃水果吗","高血压一天吃多少盐",
 "孕妇补叶酸吗","小孩吃多少肉",
]

def judge(q, ans):
    key, base = _key()
    r = httpx.post(base.rstrip("/") + "/chat/completions",
                   headers={"Authorization": "Bearer " + key},
                   json={"model": "deepseek-chat", "temperature": 0,
                         "response_format": {"type": "json_object"},
                         "messages": [{"role": "system", "content": SYS},
                                      {"role": "user", "content": f"问题：{q}\n答案：{ans}"}]},
                   timeout=20)
    d = json.loads(r.json()["choices"][0]["message"]["content"])
    return bool(d.get("answered")), d.get("why", "")

res = {"对": [], "错": [], "拒": []}
for q in QS:
    hits = search(q, k=1).get("results", [])
    if not hits:
        res["拒"].append(q); print("拒", q); continue
    ans = hits[0]["text"]
    ok, why = judge(q, ans)
    res["对" if ok else "错"].append(f"{q} → {ans[:24]}（{why}）")
    print(("对" if ok else "错"), q, "|", ans[:28], "|", why)

print(f"\n=== 自动判定 ===")
print(f"答对 {len(res['对'])} / 错答 {len(res['错'])} / 拒答 {len(res['拒'])}")
json.dump(res, open("D:/project/fitloop-kb/eval/judge30_auto.json","w",encoding="utf-8"),
          ensure_ascii=False, indent=2)
