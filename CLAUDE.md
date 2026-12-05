# 二学期中間テスト対策（高1・2026年10月）

小太郎（高1）の令和8年度2学期中間テスト対策を管理するリポジトリ。保護者（Hiro）が教材を共有し、Claude Code がドリル作成と計画の更新を担当する。

## 試験日程（高1）

| 日付 | ① 8:45 | ② 10:00 | ③ 11:15 |
|---|---|---|---|
| 10/22（木） | English A・リスニング 60分 | 古文 60分 | 地理総合 45分 |
| 10/23（金） | 数学β 60分 | 化学 60分 | — |
| 10/26（月） | 現代文 60分 | English B/BN 60分 | 歴史総合 45分 |
| 10/27（火） | 数学α 60分 | 漢文 45分 | — |

元の掲示は `materials/timetable.jpeg`。試験のない時間の控室は「地下会議」。

## 教科の状態と依頼内容

| 教科 | 状態 | 教材 | 依頼 |
|---|---|---|---|
| EA | 普通 | 単語 | 単語ドリル |
| 古文 | まずい | 本文 | （訳・文法の確認資料） |
| 地理 | 楽 | ノート | ドリル |
| 数β | まずい | — | **作成不要（考えなくて良い、と指示あり）** |
| 化学 | まずい | プリント | ドリル |
| 現代文 | 楽 | — | — |
| EB | まずい | テキスト | **印刷できる100本ノック** |
| 歴史 | 楽 | プリント | ドリル |
| 数α | 楽 | — | — |
| 漢文 | 普通 | テキスト | — |

## 時間の前提

- 平日（月〜金）: 1日約4時間
- 土日・試験期間中の午後（10/22・23・26）: 1日約6時間
- 計画合計 58時間。配分は まずい60% ・ 普通19% ・ 楽21%

## ファイル構成

- `data/plan.json` … 計画の正本（教科・試験・日別タスク・教材準備）。計画を変えるときはここだけを編集する
- `board/template.html` … 対策ボードのテンプレート（`/*__PLAN__*/null` に plan.json が埋め込まれる）
- `tools/build_board.py` … `python tools/build_board.py` で `board/index.html`（ローカル／Pages用）と `board/artifact.html`（claude.ai アーティファクト用）を生成
- `materials/<教科>/` … 共有された教材（写真・PDF・テキスト）の置き場
- `drills/<教科>/` … 作成したドリル・100本ノックの出力先（PDF）
- `tools/make_drill.py` … 一問一答ドリルの JSON（`drills/<教科>/*.json`）から問題編・解答編の PDF を作る（`python3 tools/make_drill.py <json>`。Chromium と Noto Sans CJK JP が必要）
- `TODO.md` … 残作業

教科フォルダ名: ea / kobun / chiri / math-beta / chem / gendaibun / eb / rekishi / math-alpha / kanbun / hoken（期末から）

## 対策ボード（claude.ai アーティファクト）

- URL: https://claude.ai/artifact/MWNA7B5A7waN1H6VcLbNVJ
- チェック状態はアーティファクトの共有DB（collection `checks`、doc id は `MMDD-<タスク番号>` または prep の id、値は `{done: bool}`）に保存されている
- 計画を変えたら `python tools/build_board.py` を実行し、Artifact ツールで `board/artifact.html` を上記 URL に再公開する（capabilities は db・user を維持）
- `board/index.html` を直接開いた場合、チェックはそのブラウザの localStorage に保存される（アーティファクトとは共有されない）
- タスクの並び順を変えるとチェックの対応がずれる（id が日付＋並び順のため）。完了済みの日のタスクは並べ替えない

## クラス共有ページ（教科別アーティファクト）

クラスのみんなと共有するための教科別ページ。ドリルの問題と試験日程だけを載せ、個人名・家庭の学習計画・教材写真は載せない。

- 生成: `python3 tools/build_share.py` → `drills/<教科>/*.json` を `share/template.html` に埋め込み `share/<教科フォルダ名>.html` を出力（ドリルがある教科だけ）
- ドリルを作ったら build_share.py を実行し、その教科の URL に Artifact ツールで再公開する（未公開の教科は新規公開して下の表に URL を追記）
- 削除したページ（中間の現代文・タイピングのデモ）は再公開しない。同じファイルを公開すると新しい URL のページが別にできてしまう
- ○×の記録は閲覧者ごとのブラウザ（localStorage）に保存。共有DBは使わない。キー `drill:<教科>` がいまの○×、`drill:<教科>:ever` が一度でも×をつけた問題（「間違えた問題」「間違えた単語集」はこちらで集め、○にしても消えない）
- section に "group" を付けるとメニューにグループのボタンが出る（古文は「単語・文学的知識」「文法」、時事は自動で「時事問題」）。補足は JSON の group_notes
- 単語集は `"kind": "vocab"` の JSON（units → words）で書く。`tools/vocab.py` が英日・日英・空欄補充の3グループに展開し、ページには「間違えた単語集」（×をつけた単語の一覧と解き直し）が出る
- JSON に `"menu": "simple"` を書くと、メニューがグループのボタンと「間違えた問題」だけになる（現代文で使用）
- 用語の4択カードは `"kind": "cards"` の JSON（units → cards `[語, 意味, メモ, 重要]`、まぎらわしい語の組は `confusable`、意味が重なって両方正解に見える語の組は `overlap`＝互いの誤りの選択肢にしない）で書く。`tools/cards.py` が「意味→語」「語→意味」の4択に展開する（誤りの選択肢は confusable の組を優先、語ごとに決まった乱数で毎回同じ）
- 問題を消すと通し番号がずれるので、消した記録を JSON に残す。単語集は `merged`（統合前の unit・index・消した行・統合先）、ほかのドリルは `removed`（1回の削除ごとに、消す前の section・index・問題）。build_share.py が問題番号の付け替え表を作り、ページは開いたときに閲覧者の○×を新しい番号へ移す（版は `drill:<教科>:ver`）。記録は消さない・並べ替えない
- 単語集の「日英」はタイピングで答えて自動で○×（正解の言い方は `vocab.variants()`、採点はページの JS の `grade()`）。文の形を覚える項目（`vocab.TYPING_SKIP`）は自己採点のまま。「beside A」のような A・J・N は、打っても打たなくても正解（`variants()` が両方を正解に入れる）
- 図つきの選択問題（雨温図・世界地図）は items に辞書で書く（`{"q","choices","a","note","star","fig"}`）。図は `tools/figures.py` が SVG にする。雨温図のデータは `data/climate_normals.json`（学習用の概数）、地図は `data/world_land_110m.path`（Natural Earth 110m の陸地）
- ★（重要問題）は items の3番目を 1 にする。地理はノートで強調された所と頻出の仕組み、歴史はプリントの穴埋め空欄を★にした
- 公開はデフォルト非公開。クラスに見せるには、ページの共有メニューからリンク共有をオンにしてもらう

| 教科 | URL |
|---|---|
| 地理 | https://claude.ai/artifact/SXzgdvqiZy2tuwDJq553zB |
| 歴史 | https://claude.ai/artifact/2PTLYU9jtFmew82J7Zg7XY |
| 古文 | https://claude.ai/artifact/1s6zmcm1JivHFLvxzV1Fzj |
| EA | https://claude.ai/artifact/MzPrcQJPLkEKqTse7HPzWT |
| 現代文 | （12/5 削除。`share/gendaibun.html` はリポジトリに残っている） |

### 期末（二学期期末テスト）

- 期末のドリルは `drills/<教科>/final/*.json` に置く。build_share.py が `share/<教科>-final.html`（page id `<教科>-final`）を作る。中間のページ・○×の記録とは別
- 期末の教科と試験日程は `data/final.json`。日程が決まったら各教科の `exam` を書いて build_share.py を実行し、再公開する（未定のあいだは「試験 日程未定」と出て、残り日数は出ない）
- 保健（`hoken`）は期末からの教科
- 期末の歴史の時事は `drills/rekishi/final/*-rekishi-jiji.json`（`kind: "jiji"`、全問手で書いた4択の辞書）。中間の時事（〜10/21）の続きで、出典はじじもん Scrum（https://jijimon.jp/ 読売新聞・SAPIX の週刊チェック記事）と共同通信（熊本日日新聞 https://kumanichi.com/news/zenkoku/main）。記事の本文で確かめた事実だけを出し、URL は JSON の sources に残す。続きを足すときは新しい単元として末尾に足す
- 期末の化学は全問を手で書いた4択の辞書（`{"q","choices","a","note","star"}`、choices の先頭が正解）。ページも PDF も問題ごとに選択肢を並べ替えて出す（PDF は `make_drill.mc_row` が問題文を種にした乱数で並べ替える。1文字の選択肢＝地図の記号・○× はそのまま）
- 期末の地理・歴史・保健・EA は選択肢制（自動で○×）。ドリルの JSON に `"choice": true` を書くと、`tools/choices.py` が一問一答 `[問題, 答え, 重要]` を4択の辞書にする（誤りの選択肢は同じドリルのほかの答えから、形の似たもの。問題ごとに決まった乱数で毎回同じ）。並びと数は変えないので○×の記録はずれない
  - 自動だと見当違いの選択肢が出るので、誤りの選択肢は基本的に手で決める。`"choice_wrong"`（{問題文: [誤り3つ]}）に書く（問題の形は変えない）。同じ種類の語（人物・条約・高気圧など）は `"choice_groups"`（{種類: [語…]}）に書くと、手で決めていない問題はその中から選ぶ。問題を足したら、選択肢を一覧にして見当違いがないか確認する
  - 年・度・％などの「数量の答え」は単位がそろうものだけを並べる（「8カ国連合軍」のような名前の中の数字は数量扱いしない）
  - 単語集（vocab）は `tools/vocab.py` が英日（意味の4択）と空欄補充（語形の4択）を作る。意味が重なる単語は選択肢にしない（`vocab.SYNONYMS` で手で足せる）。日英はタイピングのまま

| 教科 | URL |
|---|---|
| 歴史（No.20〜25・時事 10/22〜12/3） | https://claude.ai/artifact/V31MT6ygrB7JVRriyvBEnh |
| 地理（地図・日本の地形と自然災害・防災。範囲はノート5枚で完了） | https://claude.ai/artifact/RNGfVyas8exX3qoGFeDzrq |
| 保健 | https://claude.ai/artifact/1qhB7k6Rd6prm7J7prs1pQ |
| EA（Winds of Change・Japan 1945 の単語） | https://claude.ai/artifact/RS1Zsjwo7Yt3A75S1T3HM6 |
| 化学（電気化学：電池・電気分解） | https://claude.ai/artifact/TbfrGanH7g9xGXo8aq7XR5 |
| 現代文（げんたん 論理テーマ 395〜459） | https://claude.ai/artifact/SNkAUjZ5nGvswo4QD7qw15 |

個人用ページ（クラスには共有しない・非公開のまま）: `drills/<教科>/private/*.json` を build_share.py が1ファイル1ページで `share/<page_id>.html` にする。単語集の一部を抜き出すときは units の代わりに `"from"`（元の単語集）と `"pick"`（英語の見出しの一覧）を書く

| ページ | URL |
|---|---|
| EA 苦手単語まとめ（`ea-nigate`） | https://claude.ai/artifact/HxAZuBSZaarRJsqJ867w6g |

デモ（本番とは別ページ）: EA 日英タイピング（アーティファクトは 12/5 に削除）… `python3 tools/build_typing_demo.py` で `share/typing_demo_template.html` から `share/ea-typing-demo.html` を生成（採点ルールはスクリプト冒頭のコメント）

## 教材の受け取り

- チャットに添付された教材（写真・PDF）は `materials/<教科>/` に保存してコミットする。ファイル名は `YYYYMMDD-内容.拡張子`（例: `20261016-kobun-honbun-1.jpg`）
- 作業を始める前に `TODO.md` を確認し、終わった項目にチェックを入れる

## ドリル作成の方針

- 出力は印刷前提の PDF（A4）。問題編と解答編を分ける。`drills/<教科>/` に保存し、ユーザーにファイルとして渡す
- 教材に書かれている範囲だけから出題する。教材にない知識で問題を水増ししない
- 1周目→2周目（間違えた問題のみ）で回す前提なので、問題に通し番号を振る
- 100本ノック（EB）は1〜30／31〜60／61〜100 の3区切りで日程に割り当て済み
- 日本語フォントは Noto Sans/Serif CJK などを埋め込み、文字化けがないか PDF を画像化して確認してから渡す

## ユーザーとのやりとり

- 日本語で応答する
- 「要約して」と言われない限り要約しない。和訳などができない場合は要約で代替せず、その旨を伝える
- 論文の和訳・要約・原典の提示を求められたときは PDF で出す
