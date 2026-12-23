# Masked Synthetic Headline Pair Reading

These are hypothetical, designed development examples, not real news reports.
Read only this guide and your assigned packet; do not open source cases, the
author key, other readers' outputs, original labels, or market data. Do not
look up events. Infer nothing about SPY or investor beliefs.

Compare explicit information, not emotional tone or whether you believe a
speaker. Preserve attribution, temporal status, scope, beneficiary, numbers,
and qualifiers. A reported outcome is not independently verified truth.
A plan to prevent harm is not a report that prevention succeeded. Compatible
extra facts and omissions change information even without contradiction.
Clause order can change emphasis without changing explicit propositions.

Return a JSON list, one row per pair, with exactly these fields:
- pair_id: copy exactly.
- information_relation: same_explicit_information, different_explicit_information,
  or unclear. Same means the substantive explicit propositions agree.
- contrast_type: status_change (e.g. prospective vs asserted achievement),
  outcome_limit_added (an explicit limit on harm/impact), fact_omitted,
  emphasis_only (same propositions, foreground changed), paraphrase (same
  propositions, conservative restatement), or unclear.
- evidence_a and evidence_b: nonempty lists of exact substrings of the
  respective headline. Use quotes from BOTH versions even for an omission.
- rationale: concise explanation grounded in those words.
- ambiguity_flag: Y or N. Y if the distinction or family is contestable.
- confound_note: explain competing interpretations, or state none identified.

Diagnostic types are direction-independent: outcome_limit_added covers an
explicit limit added OR removed, whichever side contains it. Prefer it to
fact_omitted; that code covers other clause additions/removals. This is a
coding convention, not a claim of disjoint mechanisms. Status changes include
ongoing attempts versus claimed achievement, not just future versus past.
The diagnostic contrast classes can overlap. Select the most specific useful
description; flag genuine ambiguity instead of forcing an answer. These are
agent interpretations, not new human references or equity sentiment labels.
Do not assign A-E/U. Do not change the packet or consult another reader.

Save answers.json in your assigned directory, then freeze manifest.json with:
packet_sha256, guide_sha256, answers_sha256, author_key_seen:false,
other_reader_seen:false. All three SHA-256 values refer to actual file bytes.
