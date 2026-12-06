#!/usr/bin/env python3
"""クラス共有用の教科別ページ（claude.ai アーティファクト）を生成する。

drills/<教科>/*.json（一問一答ドリル）を share/template.html に埋め込み、
share/<教科フォルダ名>.html を出力する。複数の JSON がある教科は1ページにまとめる。
期末のドリルは drills/<教科>/final/*.json に置き、share/<教科フォルダ名>-final.html を出力する
（中間とは別のページ・別の○×記録。教科と試験日程は data/final.json）。

使い方:  python3 tools/build_share.py

JSON に "kind": "jiji" があるものは時事問題として扱い、教科ドリルの後ろに単元として足す。
section に "group" があると、ページのメニューにグループごとのボタンが出る（時事は「時事問題」グループ）。
共有ページには個人名や家庭の学習計画を入れない（ドリルの問題と試験日程だけ）。
公開先 URL は CLAUDE.md の「クラス共有ページ」に記録する。
"""
import json
import pathlib

import cards
import choices
import figures
import vocab

ROOT = pathlib.Path(__file__).resolve().parent.parent
# 単語集（vocab）・用語カード（cards）は一問一答・選択問題に展開してから使う
EXPAND = {"vocab": vocab.expand, "cards": cards.expand}
YEAR = 2026

# 教科ごとのアクセント色（ライト／ダーク）。淡い面の色は背景と混ぜて作る
ACCENTS = {
    "ea": ("#2d5aa8", "#8fb3f0"),
    "kobun": ("#8a3b5c", "#e3a0bd"),
    "chiri": ("#2f6f5e", "#6cc2a6"),
    "math-beta": ("#5a4aa0", "#b3a6f0"),
    "chem": ("#a0522d", "#f0a77a"),
    "gendaibun": ("#7a5c1e", "#e0c27a"),
    "eb": ("#1f6f8b", "#7cc7e0"),
    "rekishi": ("#7d3c2a", "#e3a590"),
    "math-alpha": ("#4a5aa0", "#a6b3f0"),
    "kanbun": ("#5c6b2a", "#c2d17a"),
    "hoken": ("#2a6f8a", "#7cc3de"),
}


def mix(color, base, t):
    """color を割合 t で base に混ぜた色（#rrggbb）。"""
    c = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(b[k] + (c[k] - b[k]) * t):02x}" for k in range(3))


def exam_info(plan, subject):
    for day in plan["exams"]:
        for p in day["periods"]:
            if p["subject"] == subject:
                m, d = (int(x) for x in day["date"].split("/"))
                label = f"{day['date']}（{day['weekday']}）{p['period']}"
                return label, f"{YEAR}-{m:02d}-{d:02d}", p["label"]
    raise KeyError(subject)


def arrange(raw, remap=None):
    """ページに並べる順のセクションを作る。各問題には、版をまたいで同じ問題を指すキーも付ける。

    単語集（kind: "vocab"）は英日・日英・空欄補充の問題に、用語カード（kind: "cards"）は4択問題に展開する。
    時事（kind: "jiji"）は教科のドリルのあとに「時事問題」グループとして並べる。
    remap は {ドリルの番号: キーを次の版のキーに直す関数}（古い版のキーを新しい版にそろえるときに使う）。
    """
    drills = [EXPAND[d["kind"]](d) if d.get("kind") in EXPAND else d for d in raw]
    drills = [choices.convert(d) for d in drills]   # "choice": true のドリルは一問一答を4択にする
    main = [i for i, d in enumerate(drills) if d.get("kind") != "jiji"] or list(range(len(drills)))
    jiji = [i for i, d in enumerate(drills) if d.get("kind") == "jiji"]
    sections, keys = [], []
    for di, group in [(i, None) for i in main] + [(i, "時事問題") for i in jiji]:
        fn = (remap or {}).get(di, lambda k: k)
        for si, s in enumerate(drills[di]["sections"]):
            s = {**s, "group": group} if group else s
            sections.append(s)
            for ii, it in enumerate(s["items"]):
                if raw[di].get("kind") == "vocab":
                    keys.append(fn((di, s["group"], it["w"] if isinstance(it, dict) else it[3])))
                else:
                    keys.append(fn((di, s.get("group"), si, ii)))
    return drills, sections, keys


def history(d):
    """ドリルの変更の履歴を古い順に [(前の版, 後の版, キーを後の版に直す関数), ...] で返す。

    単語集は merged（単語の統合）、ほかのドリルは removed（問題の削除。1回の削除が1件）か
    added（最後に単元を足した。時事より前に並ぶドリルで、時事の番号がずれるとき）を記録する。
    """
    steps = []
    if d.get("kind") == "vocab":
        # added（最後に単元を足した記録）。キーは単語番号なので、足す前の版を作れば付け替え表ができる
        assert not (d.get("added") and d.get("merged")), "added と merged を同じ単語集で使う形には未対応"
        after = d
        for batch in reversed(d.get("added", [])):
            n = len(batch["units"])
            assert [u["unit"] for u in after["units"][-n:]] == batch["units"], "added の単元は単語集の最後に並べる"
            before = {**after, "units": after["units"][:-n]}
            steps.insert(0, (before, after, lambda k: k))
            after = before
        vs = vocab.versions(d)
        for i, m in enumerate(d.get("merged", [])):
            wmap = vocab.wid_map(vs[i], vs[i + 1], m)
            steps.append((vs[i], vs[i + 1], lambda k, wmap=wmap: (k[0], k[1], wmap[k[2]])))
        return steps
    after = d
    # added（ドリルの最後に単元を足した記録）。時事は教科のドリルのあとに並ぶので、足すと時事の番号がずれる。
    # 足す前の版を作れば、キーは変わらないので付け替え表ができる（removed と同時には使わない）
    assert not (d.get("added") and d.get("removed")), "added と removed を同じドリルで使う形には未対応"
    for batch in reversed(d.get("added", [])):
        n = len(batch["sections"])
        assert [s["title"] for s in after["sections"][-n:]] == batch["sections"], "added の単元はドリルの最後に並べる"
        before = {**after, "sections": after["sections"][:-n]}
        steps.insert(0, (before, after, lambda k: k))
        after = before
    for batch in reversed(d.get("removed", [])):
        secs = [{**s, "items": list(s["items"])} for s in after["sections"]]
        titles = [s["title"] for s in secs]
        gone = {(titles.index(r["section"]), r["index"]) for r in batch["items"]}
        for r in sorted(batch["items"], key=lambda r: r["index"]):
            secs[titles.index(r["section"])]["items"].insert(r["index"], r["item"])
        before = {**after, "sections": secs}

        def fn(k, gone=gone):
            di, group, si, ii = k
            if (si, ii) in gone:
                return ("消した問題",)
            return (di, group, si, ii - sum(1 for g in gone if g[0] == si and g[1] < ii))
        steps.insert(0, (before, after, fn))
        after = before
    return steps


def migrations(raw):
    """変更の前後の、問題の通し番号の付け替え表（版 i → i+1 の {古い番号: 新しい番号}、消えたら null）。"""
    hist = [(di, h) for di, d in enumerate(raw) if (h := history(d))]
    # ページの版は付け替え表の数で数えるので、履歴を持つドリルは1ページに1つまで
    assert len(hist) <= 1, "履歴（merged・removed）を持つドリルが1ページに2つ以上ある"
    out = []
    for di, steps in hist:
        for before, after, fn in steps:
            _, _, old = arrange(raw[:di] + [before] + raw[di + 1:], {di: fn})
            _, _, new = arrange(raw[:di] + [after] + raw[di + 1:])
            pos = {k: n for n, k in enumerate(new, 1)}
            out.append({str(n): pos.get(k) for n, k in enumerate(old, 1) if pos.get(k) != n})
    return out


def main():
    plan = json.loads((ROOT / "data/plan.json").read_text(encoding="utf-8"))
    tpl = (ROOT / "share/template.html").read_text(encoding="utf-8")
    by_folder = {v["folder"]: k for k, v in plan["subjects"].items()}
    midterm = {"course": "二学期中間テスト（高1）", "page_title": "中間ドリル"}

    for folder, subject in by_folder.items():
        files = sorted((ROOT / "drills" / folder).glob("*.json"))
        if files:
            build(tpl, folder, files, folder, {**midterm, **exam_of_plan(plan, subject)})
        # drills/<教科>/private/*.json は1ファイル1ページの個人用（JSON の page_id がページの名前と記録のキー）
        for f in sorted((ROOT / "drills" / folder / "private").glob("*.json")):
            build(tpl, folder, [f], json.loads(f.read_text(encoding="utf-8"))["page_id"],
                  {**midterm, **exam_of_plan(plan, subject)})

    # 期末（drills/<教科>/final/*.json → share/<教科>-final.html）
    final = json.loads((ROOT / "data/final.json").read_text(encoding="utf-8"))
    for subject, v in final["subjects"].items():
        files = sorted((ROOT / "drills" / v["folder"] / "final").glob("*.json"))
        if files:
            build(tpl, v["folder"], files, f"{v['folder']}-final",
                  {"course": final["course"], "page_title": "期末ドリル", **exam_of_final(v)})


def exam_of_plan(plan, subject):
    exam, exam_date, label = exam_info(plan, subject)
    return {"exam": exam, "exam_date": exam_date, "label": label}


def exam_of_final(v):
    """data/final.json の教科の試験日程（未定なら exam_date は空で、ページに残り日数を出さない）。"""
    e = v.get("exam")
    if not e:
        return {"exam": "日程未定", "exam_date": "", "label": v["label"]}
    m, d = (int(x) for x in e["date"].split("/"))
    return {"exam": f"{e['date']}（{e['weekday']}）{e['period']}", "exam_date": f"{YEAR}-{m:02d}-{d:02d}",
            "label": v["label"]}


def build(tpl, folder, files, page_id, term):
    raw = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    drills, sections, _ = arrange(raw)
    main = [d for d in drills if d.get("kind") != "jiji"] or drills
    jiji = [d for d in drills if d.get("kind") == "jiji"]
    exam, exam_date, course = term["exam"], term["exam_date"], term["label"]
    # 図つきの選択問題（辞書の問題）は SVG を作って持たせる
    sections = [{**s, "items": [{**it, "svg": figures.render(it)} if isinstance(it, dict) else it
                                for it in s["items"]]} for s in sections]
    has_map = any(isinstance(it, dict) and "map" in it.get("fig", {}) for s in sections for it in s["items"])
    group_notes = {k: v for d in main for k, v in d.get("group_notes", {}).items()}
    if jiji:
        group_notes["時事問題"] = jiji[0].get("range", "")
    data = {
        "id": page_id,
        "course": f"{term['course']}・{course}",
        "title": " ／ ".join(d["title"] for d in main),
        "exam": exam,
        "exam_date": exam_date,
        "source": "、".join(d.get("share_source", "授業ノート") for d in drills),
        "updated": max(d["date"] for d in drills),
        "group_notes": group_notes,
        "vocab": [w for d in main for w in d.get("vocab", [])],
        "sections": sections,
        # "simple" ならメニューをグループのボタンと「間違えた問題」だけにする
        "menu": next((d["menu"] for d in raw if d.get("menu")), ""),
        "migrations": migrations(raw),
    }
    light, dark = ACCENTS[folder]
    page = (tpl.replace("__TITLE__", raw[0].get("page_title", f"{course} {term['page_title']}"))
               .replace("__ACCENT_SOFT_LIGHT__", mix(light, "#ffffff", 0.12))
               .replace("__ACCENT_SOFT_DARK__", mix(dark, "#1a201d", 0.16))
               .replace("__ACCENT_LIGHT__", light)
               .replace("__ACCENT_DARK__", dark)
               .replace("<!--__FIG_DEFS__-->", figures.defs() if has_map else "")
               .replace("/*__DRILL__*/null", json.dumps(data, ensure_ascii=False)))
    out = ROOT / "share" / f"{page_id}.html"
    out.write_text(page, encoding="utf-8")
    n = sum(len(s["items"]) for s in sections)
    print(f"{out.relative_to(ROOT)}  ({course}・{n}問)")

if __name__ == "__main__":
    main()
