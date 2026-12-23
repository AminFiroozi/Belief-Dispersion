# Russia-Ukraine Masked Headline Readings

status EXPLORATORY agent interpretations, not human-reference labels

## Scope

Read only `blind_russia_ukraine.jsonl` for data: 15 windows, 186 headline appearances, and 153 unique record IDs. `annotations.json` contains one authored row per unique ID. `window_readings.json` contains one authored overview per window, all of its headline IDs, and at least two record-ID citations inside each reading. Identical records retain one interpretation across overlapping windows; distinct IDs remain separate even when their wording closely resembles another title.

No corpus, labels, references, thresholds, or other readers' outputs were read or changed. No external API, download, or market outcome was consulted. Original headline substrings, including Unicode punctuation, are preserved in evidence. No A-E/U assignments or SPY-label correctness judgments are made.

## Reading Approach

Descriptions of command changes, diplomacy, military organization, and policy reactions are not automatically harmful developments. Question titles, plans, aid commitments, and prevention pledges do not establish completed outcomes. Attribution alone does not make every statement unresolved: a reported present territorial condition or acknowledged crossing differs from a contested capture claim, accusation, or forecast. Broad regional-security, humanitarian, domestic-policy, and energy perspectives remain legitimate topic context.

Generic day-count or what-we-know titles retain their low-information status. Live-blog wording does not erase concrete content: a command replacement, attack warning, or damaged pipeline is read on its stated substance. Sparse rhetorical titles remain descriptive or unresolved when they do not specify an action or consequence. No absence-of-harm or quiet-period inference is drawn from missing information.

Achieved sanctions waivers are relief to their targets, not evidence of improved Ukrainian security. Personal reassurance is narrow psychological relief, not food-shortage resolution. The reported forced naval retreat is attributed military mitigation, not independently verified safe passage. Weapons arrival establishes delivery rather than demonstrated interception or reduced damage. The limited effectiveness of pressure is an explicit bounded outcome; a territorial fraction, unspecified success, or denial of wider-war intent is not automatically a harm bound.

Mixed-development tags are restricted to explicitly distinct opposed developments, with evidence for both: planned Ukrainian support versus Russian consolidation, and confidence in potential Ukrainian recovery versus a warrant targeting its official. Mixed reactions, promise-and-risk rhetoric, and simultaneous organizational changes and fighting are not automatically such pairs. These tags describe text and stated domains, not a common directional scale.

## Limits

The known header topic and selection of 26 windows at pC >= .8 limit masking; this is exploratory close reading, not independent validation. Only the assigned 15-window packet was examined. Each window is understood to contain all usable relevant A-E/U titles, so a harmful title need not belong to C. Labels and sources remain hidden; any later frozen-label join belongs to the parent workflow.

`session_offset` is a zero-based rank of observed news sessions, not elapsed time or a verified publication timestamp. Embedded dates or publication-year text are not independently validated. Headline-only interpretation cannot supply omitted article details, sources, casualties, legal terms, or implemented policy effects. Explicit world harm does not establish a bearish SPY implication.

## Freeze And Validation

The accompanying manifest records byte-level SHA-256 hashes of the packet, annotations, and window readings. Validation is limited to these authored outputs against this packet: exact record and window coverage, unique IDs, allowed tags, exact evidence substrings, complete in-window membership, required fields, and at least two in-window record-ID citations per overview. No integration validation or project tests are duplicated.
