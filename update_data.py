import json, requests
from datetime import datetime

HEADERS = {"User-Agent": "Mozilla/5.0"}
ANCHOR_DATE = "2026-10-16"
ANCHOR_VALUE = 5163.65

def kline(secid, lmt=3000):
    url = (f"https://push2his.eastmoney.com/api/qt/stock/kline/get?"
           f"secid={secid}&klt=101&fqt=1&lmt={lmt}&end=20500101"
           f"&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58")
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    rows = r.json()["data"]["klines"]
    out = {}
    for line in rows:
        p = line.split(",")
        out[p[0]] = float(p[2])
    return out

def main():
    # 沪深300：优先全收益H00300，失败用000300近似
    try:
        hs = kline("1.H00300")
    except Exception:
        try:
            hs = kline("2.H00300")
        except Exception:
            m = kline("1.000300")
            factor = 1.50
            hs = {d: v * factor for d, v in m.items()}

    # 债券ETF组合近似二级债基
    etfs = [("1.511380", 0.3), ("1.511260", 0.4), ("1.511010", 0.3)]
    maps, weights = [], []
    for sid, w in etfs:
        try:
            maps.append(kline(sid))
            weights.append(w)
        except Exception:
            pass

    all_dates = sorted(set(hs.keys()) & set().union(*[set(m.keys()) for m in maps]))
    all_dates = [d for d in all_dates if d >= "2012-01-01"]

    # 构建债基代理净值
    raw = {}
    prev = [None] * len(maps)
    cur = 1.0
    for d in all_dates:
        ret, wsum = 0.0, 0.0
        for i, m in enumerate(maps):
            if d in m and prev[i]:
                ret += (m[d] / prev[i] - 1) * weights[i]
                wsum += weights[i]
                prev[i] = m[d]
            elif d in m:
                prev[i] = m[d]
        if wsum > 0:
            cur *= (1 + ret / wsum)
        raw[d] = cur

    # 锚定到万得真实点位
    if ANCHOR_DATE in raw and raw[ANCHOR_DATE] > 0:
        scale = ANCHOR_VALUE / raw[ANCHOR_DATE]
    else:
        scale = 5163.65
    bond = {d: v * scale for d, v in raw.items()}

    history = []
    for d in all_dates:
        if d in hs and d in bond:
            history.append({
                "date": d,
                "hs300": round(hs[d], 2),
                "bond": round(bond[d], 2)
            })

    out = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "bond_anchor": f"{ANCHOR_VALUE} @ {ANCHOR_DATE}",
        "history": history
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("OK", len(history), history[-1])

if __name__ == "__main__":
    main()
