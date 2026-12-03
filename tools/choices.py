"""一問一答の問題を4択の選択問題に変える（期末の地理・歴史・保健・EA）。

ドリルの JSON に "choice": true があると、build_share.py と make_drill.py が使う。
一問一答の問題 [問題, 答え, 重要] を {"q", "choices", "a", "note", "star"} にする（もとから選択問題のものはそのまま）。
問題の並びと数は変えないので、共有ページの○×の記録（問題の通し番号）はずれない。

誤りの選択肢は、同じドリルのほかの問題の答えから「答えの形が似ているもの」を選ぶ。
  - 年や数字の答えには数字の答え（単位がそろうもの）、
  - 「A・B・C」のように複数の答えには、同じ数のもの（足りなければ1つだけ入れかえた組を作る）、
  - 「〜条約」「〜運動」のように終わりが同じもの、カタカナ語にはカタカナ語、同じ単元のもの を優先する。
選び方は問題ごとに決まった乱数なので、何度作り直しても同じ選択肢になる。
自動で作ると不自然になる問題は、JSON の問題を辞書（choices つき）で書けば、それがそのまま使われる。
誤りの選択肢を手で決めるときは、JSON の "choice_wrong"（{問題文: [誤り, 誤り, 誤り]}）に書く（問題の形は変えない）。
同じ種類の語（人物・条約・高気圧の名前など）は JSON の "choice_groups"（語のリストのリスト、または {種類: [語, ...]}）に書くと、
答えがその中にある問題は、まず同じリストの語から誤りの選択肢を選ぶ。
"""

import random
import re

SEP = "・"
KATA = re.compile(r"[ァ-ヶー＝]")
DIGIT = re.compile(r"[0-9０-９]")


def norm(s):
    """比べるための形（かっこの中・空白・「（例）」を除く）。"""
    s = re.sub(r"（例）", "", s)
    s = re.sub(r"[（(][^）)]*[）)]", "", s)
    return re.sub(r"\s", "", s)


def parts(s):
    if s.startswith("（例）") or len(s) > 40:
        return [s]
    return [p for p in norm(s).split(SEP) if p] if SEP in norm(s) else [s]


# 数量の答え（年・度・％など）とみなす単位。「8カ国連合軍」「ヴィルヘルム2世」のような名前は数量ではない
UNITS = ("年", "年代", "月", "日", "世紀", "度", "分", "km", "%", "％", "週", "週間", "週目", "週未満", "歳代", "歳",
         "時間", "人", "万人", "回", "倍", "")
NUM = re.compile(r"^(約|東経|西経|北緯|南緯|妊娠満|国土の約)?[0-9０-９]")


def numeric(s):
    n = norm(s)
    return bool(NUM.match(n)) and unit(s) in UNITS


def unit(s):
    """数字の答えの単位（「1935年」→「年」、「6〜8週間」→「週間」）。"""
    m = re.findall(r"[0-9０-９]+([^0-9０-９〜～・、]*)", norm(s))
    return m[-1] if m else ""


def kata_ratio(s):
    n = norm(s)
    return len(KATA.findall(n)) / max(1, len(n))


def score(a, c, same_section):
    na, nc = norm(a), norm(c)
    s = 0.0
    da, dc = numeric(a), numeric(c)
    if da != dc:
        s -= 10
    elif da:
        s += 4 + (4 if unit(a) == unit(c) else -12)   # 単位のちがう数（年と度など）は並べない
    pa, pc = len(parts(a)), len(parts(c))
    s += 4 if pa == pc else -8
    ra, rc = kata_ratio(a), kata_ratio(c)
    s += 2 if (ra > 0.5) == (rc > 0.5) else -1
    if a.startswith("（例）") != c.startswith("（例）"):
        s -= 10
    for k in (3, 2, 1):
        if len(na) > k and len(nc) > k and na[-k:] == nc[-k:]:
            s += k + 1
            break
    s -= 3 * abs(len(na) - len(nc)) / max(len(na), len(nc), 1)
    if same_section:
        s += 1.5
    return s


def conflicts(a, c):
    """同じ答えか、片方がもう片方をふくむ（「委任統治」と「委任統治領」など）なら使わない。"""
    na, nc = norm(a), norm(c)
    if not na or not nc:
        return True
    return na == nc or (min(len(na), len(nc)) >= 2 and (na in nc or nc in na))


def distractors(q, a, pool, rng, n=3, groups=()):
    """pool は [(答え, 単元の番号), ...]、a の単元は pool の中で同じ単元を優先するために使う。"""
    sec = next((si for ans, si in pool if ans == a), None)
    group = next((g for g in groups if a in g), None)
    if group:   # 同じ種類の語から選ぶ（足りなければ下の自動の選び方で足す）
        pool = [(x, sec) for x in group if x != a] + pool
    cands = {}
    for ans, si in pool:
        if conflicts(a, ans) or ans in cands:
            continue
        cands[ans] = score(a, ans, si == sec) + rng.random() * 1.5 + (100 if group and ans in group else 0)
    ranked = sorted(cands, key=lambda c: -cands[c])
    out = []
    for c in ranked:
        if all(not conflicts(c, o) for o in out):
            out.append(c)
        if len(out) == n:
            break
    # 複数の答え（A・B・C）で、同じ数の答えが足りなければ、1つだけ入れかえた組を作る
    pa = parts(a)
    if len(pa) > 1 and not (group and all(c in group for c in out)):   # 同じ種類の語から選べたときはそのまま
        good = [c for c in out if len(parts(c)) == len(pa)]
        if len(good) < n:
            # 入れかえる語は、同じ単元の複数の答えの中から選ぶ（ほかの単元の語だと意味の通らない組になる）
            singles = [p for ans, si in pool if si == sec and len(parts(ans)) > 1 for p in parts(ans)
                       if all(not conflicts(p, x) for x in pa)]
            singles = sorted(set(singles), key=lambda p: -score(pa[0], p, False) - rng.random())
            tries = 0
            while len(good) < n and singles and tries < 50:
                tries += 1
                i = rng.randrange(len(pa))
                new = pa[:i] + [singles[rng.randrange(min(8, len(singles)))]] + pa[i + 1:]
                cand = SEP.join(new)
                if all(norm(cand) != norm(g) for g in good + [a]):
                    good.append(cand)
            out = good[:n]
    return out


def convert(data):
    """sections の一問一答を4択にした新しいドリルを返す（"choice" がなければそのまま）。"""
    if not data.get("choice") or "vocab" in data:   # 単語集は vocab.expand が選択肢を作る（日英はタイピングのまま）
        return data
    pool = [(it[1], si) for si, s in enumerate(data["sections"]) for it in s["items"] if isinstance(it, list)]
    groups = data.get("choice_groups", [])
    if isinstance(groups, dict):   # {種類の名前: [語, ...]} でも書ける
        groups = list(groups.values())
    sections = []
    for si, s in enumerate(data["sections"]):
        items = []
        for it in s["items"]:
            if isinstance(it, dict):
                items.append(it)
                continue
            q, a, *rest = it
            rng = random.Random(f"{data['title']}|{q}")
            fixed = data.get("choice_wrong", {}).get(q)
            wrong = fixed if fixed else distractors(q, a, [(x, i) for x, i in pool if not (x == a and i == si)] + [(a, si)], rng,
                                groups=groups)
            choices = [a] + wrong
            rng.shuffle(choices)
            # 記述の解答例は、選択肢では「（例）」を付けない（どれも解答例なので）
            choices = [re.sub(r"^（例）", "", c) for c in choices]
            items.append({"q": q, "choices": choices, "a": re.sub(r"^（例）", "", a), "note": "", "star": rest[0] if rest else 0})
        sections.append({**s, "items": items})
    return {**data, "sections": sections}
