# DS-930 補完スキルパック（条文対応マップ＋予防台帳）

デジタル庁 DS-930「AI 駆動開発実践ガイドブック」v1.0（2026-12-17、Informative）を
実務の点検に翻訳するための参考スキル2本と、仕様で拾えない推論の失敗型を扱う補助スキルのパック。

> 公式文書ではない。DS-930 は参考（Informative）であり、拘束規範は統一基準群・DS-920 等。
> 本パックは原文を再配布せず、節番号つきの要約と実装だけを置く。

**理屈（要約）**: 品質を上げる装置ではなく、**既知の品質低下＝不変条件の破れ**を
決定論的に止めるゲート。詳細は [docs/rationale.md](docs/rationale.md)、
謝辞・出典は [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md)。

- 公開ページ: https://amphibians-o.github.io/ds930-quality-gate-skills/
- リポジトリ: https://github.com/amphibians-o/ds930-quality-gate-skills

## 収録

| パス | 役割 |
|---|---|
| `skills/ds930-conformance-map/SKILL.md` | 条項を「機械チェック／人手確認」に割り付ける手順 |
| `skills/ds930-conformance-map/references/provision-map.md` | 節番号ごとの割付表（要約） |
| `skills/ds930-conformance-map/scripts/ds930_gate.py` | 決定論的スクリーニングの参考実装（stdlib のみ） |
| `skills/prevention-ledger/SKILL.md` | 条文で拾えない反パターン（ループ・誤謬・バイアス）の検知と別経路探索 |
| `skills/prevention-ledger/references/registry.json` | トリガ9・AP27・別経路7の可変レジストリ |
| `skills/prevention-ledger/references/fixtures.json` | 14件のテスト用思考ログ（陽性8・対照6） |
| `skills/prevention-ledger/scripts/` | `registry_check.py` / `trigger_scan.py` / `ledger_stats.py` |
| `tests/run_checks.py` | オフライン自己検査 |
| `tests/gate_degradation_test.py` | 品質低下を注入してゲートを試験（12シナリオ） |
| `docs/rationale.md` | なぜ品質低下を止めるゲートとして使えるかの理屈・限界 |
| `ACKNOWLEDGEMENTS.md` | 謝辞・出典・ライセンス（DS-930・Wikipedia・研究文献） |

## インストール（Agent Skills 形式）

`skills/` の2ディレクトリを、利用するエージェントのスキル置き場へコピーする。
各 `SKILL.md` は agent skills の frontmatter（name / description）を持つ。

## 使い方（要約）

1. 対象リポジトリで `python3 skills/ds930-conformance-map/scripts/ds930_gate.py <repo>` を実行。
   - AGENTS.md の有無・行数（目安200行未満）、秘密情報パターン、テストの有無、危険な権限設定、
     git の未コミット差分規模（10ファイル/300行が既定）を検査。exit 1 = 失敗あり。
   - テスト欠落も失敗にしたい場合は `--require-tests`（既定は warn 止まり）。
2. `references/provision-map.md` で、各条項の「機械可／一部／人手」を埋める。
   ゲート通過を「適合」と書かない。最終判断・受入・責任は人間に残す。
3. 条文でスクリーニングできない推論の失敗（言い換え反芻、誤二分法、埋没費用、チェリーピッキング等）は
   `prevention-ledger` を使う: トリガ T1–T9 → AP → 別経路 D1–D7 → 台帳へ1行。
   台帳スキーマと学習ループ（candidate → trial → promoted / retired）は同 `SKILL.md`。

## 導入は条件付き（オンデマンド・常用しない）

- **既定は呼ばない。** 呼ぶのは、本人が名指ししたとき／DS-930 や品質低下ゲートの点検を依頼されたとき／公開・マージ前の点検を依頼されたとき／ゲートの変更を頼まれたときだけ。
- 毎ターンの自己点検、通常の制作・執筆・コーディング、自動の定期実行には使わない（性能低下・スロップのリスクを避ける）。
- **スロップ停止（2回で方向転換）**: 呼び出しごとに changed（結論が変わったか）・caught（止めた劣化）・cost を1行残す。同じ用途で2回続けて changed=false または caught=0 なら止めて本人に報告し、別方向（テスト追加・人手チェック・別スキャナ・独立レビュー）へ切り替える。言い換えや復唱で出力が増えるなら1回でも止める。

## 証拠の状態（誇張しない）

- フィクスチャ14件での比較（同一モデル）: スキル適用 8/8検知・0/6誤検知、
  **スキルなしベースラインも 8/8・0/6** ＝ 検知の上乗せは0。
- 機械 regex トリガのみ: 既定 5/8・誤検知1/6 → 過敏設定 6/8・1/6。
- 予防台帳あり/なしの小規模 A/B（小説・3D、各1単位）: 0不合格 対 0不合格。
- したがって本パックは**暫定の補助**であり、成果物品質の向上は未確認。
  品質ゲートの主役にしない（DS-930 §1.6.3 の「生成AIによる評価のみをもって
  品質ゲートの通過条件としない」に沿う）。

## 自己検査

```bash
python3 tests/run_checks.py            # pack 自体の自己検査
python3 tests/gate_degradation_test.py # 品質低下の注入テスト（12シナリオ）
```

- frontmatter 検証、registry 整合性、トリガ走査、台帳集計、ゲートの自己試験（良/悪リポジトリ）、
  ローカルパス・識別子の混入検査をオフラインで行う。
- 品質低下テスト: 清浄0・良性の紛らわしい文字列0（誤検知なし）。長すぎるAGENTS.md・
  秘密のハードコード・危険権限・複合3件・過大差分・（`--require-tests` 時の）テスト欠落は検出。
  一方、空の tests ディレクトリはテストと見なさない（テストファイルのみ数える）。
  意味的劣化（アサーションなしテスト・例外握り潰し・存在しない import）は検出できない既知の範囲外。

## ライセンスと出典

- 本パックのオリジナル部分: MIT（`LICENSE`）。
- 謝辞・出典: `ACKNOWLEDGEMENTS.md`（DS-930、Wikipedia CC BY-SA 4.0、研究文献）、`NOTICE.md`。
