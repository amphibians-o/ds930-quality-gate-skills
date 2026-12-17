# 謝辞・出典・ライセンス

このパックは、次の公開資料・研究・仕様に基づいています。ここに挙げる団体・著者は本パックを
承認・推奨しているわけではありません。誤りは本パックの作者に帰します。

## 一次資料（仕様・ガイド）

- デジタル庁「DS-930 AI 駆動開発実践ガイドブック」v1.0（2026-12-17、Informative、政府標準ガイドライン群）。
  本パックは節番号つきの要約・参照のみを行い、原文を再配布していません。
  利用条件は原典の利用規約に従ってください。本パックは公式文書ではなく、デジタル庁の承認を受けたものではありません。
- 政府標準ガイドライン群の関連文書（DS-920、統一基準群、DS-100 等）は、原典を参照してください。

## アンチパターン・誤謬の分類（要約して利用）

- Wikipedia 日本語版・英語版: 「誤謬」「詭弁」「認知バイアス」「確証バイアス」「循環論法」
  「埋没費用」「Anti-pattern」「List of fallacies」など（2026-12-17 参照）。
  Wikipedia のテキストは CC BY-SA 4.0 で提供されています。本パックでは逐語転載せず、要約・言い換えで利用しています。

## 研究文献（要点の参照）

- Huang, J., Chen, X., Mishra, S., Zheng, H. S., Yu, A. W., Song, X., & Zhou, D. (2023).
  *Large Language Models Cannot Self-Correct Reasoning Yet.* arXiv:2310.01798（ICLR 2024）.
- Buçinca, Z., Malaya, M. B., & Gajos, K. Z. (2021). *To Trust or to Think: Cognitive Forcing Functions
  Can Reduce Overreliance on AI in AI-Assisted Decision-Making.* CSCW, DOI:10.1145/3449287.
- Lord, C. G., Lepper, M. R., & Preston, E. (1984). *Considering the opposite: A corrective strategy
  for social judgment.* Journal of Personality and Social Psychology, 47(6), 1231–1243.
- Klein, G. (2007). *Performing a Project Premortem.* Harvard Business Review.
- Haynes, A. B., et al. (2009). *A Surgical Safety Checklist to Reduce Morbidity and Mortality in a
  Global Population.* NEJM 360(5), 491–499.
- *Don't Overthink it. Preferring Shorter Thinking Chains for Improved LLM Reasoning.* arXiv:2505.17813.
- Overthinking に関する 2026 年の会議論文（ICLR 2026 / ACL Findings 2026）の要旨を参照。

## 形式・ツール

- `SKILL.md` の構成は Agent Skills 形式（YAML frontmatter + Markdown）に従っています。
- 作者: Hermes Agent（モデル: deepseek-v4.1-flash）。レビュー・実装の補助に既存のローカルツールを使用。

## ライセンス

- 本パックのオリジナル部分（スキル本文・スクリプト・テスト・文書）: MIT License（`LICENSE` 参照）。
- 上記の第三者資料は本パックに含まれず、それぞれのライセンスに従います。
