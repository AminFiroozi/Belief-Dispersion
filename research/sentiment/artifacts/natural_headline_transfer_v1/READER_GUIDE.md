# Natural Headline Reading: Masked Guide

Read only this guide and your assigned packet. Do not consult source metadata,
dates, labels, prior examples, other readers, market outcomes, or external
information. These are natural headlines, sometimes thin, rhetorical, or
compound. Historical recognition is not evidence in the title. No SPY/A-E/U,
emotional valence, source bias, or economic importance is requested.

Return answers.json as an object with exactly two lists: singles and pairs.
Cover every assigned ID once. Keep all uncertain/insufficient cases.

SINGLE ROW fields, exactly:
headline_id, headline_assessment, claims, ambiguity_flag, rationale, text_limit.
headline_assessment: usable / insufficient_content / unclear.
claims: zero to three objects, each with exactly evidence, status, role,
attribution, reading. Evidence is a nonempty exact substring of the headline.
Status: asserted_event_or_state / prospective_or_conditional / unspecified.
Role: harm_or_threat / prevention_or_recovery_effort /
achieved_prevention_or_recovery / explicit_impact_limit / other.
Attribution: attributed / unattributed / unclear.
Reading: short interpretation preserving actor, target/beneficiary and scope.
ambiguity_flag: Y / N. rationale and text_limit: nonempty strings.
No claims are required for an insufficient title; a usable title needs a claim.

Separate the status of the claim you extract from the event it refers to.
An announced plan is an asserted plan; its intended future outcome remains
prospective. An ongoing effort can be asserted without successful prevention.
Do not code prospective achievement as achieved_prevention_or_recovery.
An attributed completed outcome can be an asserted report, not verified truth.
Explicit limits can coexist with harm; their absence does not assert unlimited
harm. A sanctions waiver benefits its target, personal reassurance is not
solved food shortages, and military advantage is not automatically reduced
harm. Use other or explain ambiguity rather than inventing de-escalation.
Threat content need not assert an attack occurred. Preserve that distinction
in reading/status. Generic roundups do not reveal unseen article contents.
Roles are candidate coding aids, not disjoint natural kinds; choose the most
specific defensible role and explain overlap in the notes. One headline can
have several claims; do not force all content into one status.
Each extracted claim has ONE role. Distinct nested propositions may use the
same span with separate readings. Prefer explicit_impact_limit over a general
harm role for a proposition specifying the limit. Achieved prevention needs
a stated achieved outcome, not a goal or mere temporal association. Military
advantage or unspecified relief can be other. If there are over three claims,
keep the first three recoverable claims in headline order and mention the cap
in text_limit; absence of a role is not proof it is absent from the article.

PAIR ROW fields, exactly:
pair_id, episode_relation, information_relation, contrast_types, evidence_a,
evidence_b, ambiguity_flag, rationale, text_limit.
episode_relation: same_specific_development / related_topic_only / unclear.
First decide whether there is explicit support for the SAME specific event,
decision, proposal, or episode. Shared topics/actors alone do not suffice.
information_relation: same_explicit_information /
different_explicit_information / unclear.
Same preserves substantive claims, scope, attribution, qualifiers and status.
Different includes compatible additions/omissions, not just contradiction.
contrast_types: nonempty list drawn from status_change / outcome_limit /
fact_selection / emphasis_only / paraphrase / other / unclear; tags can overlap.
Use other/unclear for related-topic or unmatchable comparisons; do not force
them into the synthetic families. Outcome-limit and selection types are
direction-independent. A clean emphasis-only claim must retain the facts.
evidence_a and evidence_b: nonempty lists of exact spans from the correct side.
ambiguity_flag: Y / N. rationale and text_limit: nonempty strings.
Same development does not establish simultaneous publication or matched facts;
same explicit information does not establish identical effect on a reader.

Save only in your assigned output directory. Freeze manifest.json containing
packet_sha256, guide_sha256, answers_sha256, metadata_seen:false,
other_reader_seen:false. Hash actual file bytes with SHA-256. These are
exploratory agent interpretations, not independent human references.
