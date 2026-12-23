# Iran-Israel Masked Packet Readings

status EXPLORATORY agent interpretations, not human-reference labels

## Scope

Read only `blind_iran_israel.jsonl` for data: all 11 windows, 89 headline appearances, and 63 unique record IDs. `annotations.json` contains one manually authored interpretation per unique record; repeated records share that single interpretation. `window_readings.json` contains one authored overview per window. Its `headline_ids` select actual in-window records supporting the overview, with at least two per window; they are evidence selections, not exhaustive inventories. Each window row has only `window_id`, `headline_ids`, `reading`, and `text_limit`.

The original corpus, labels, and references are unchanged. No CASEBOOK, reading key, window summary, raw parquet, prior rationale, other reader output, market outcome, API, or download was consulted. The topic header was visible. Labels, sources, and dates were not supplied as separate fields; incidental strings in titles were preserved without source guessing or treating them as verified session dates.

## Limits

These are exploratory semantic overlays, not relabelings of A-E/U. The parent will join frozen labels only after interpretation. The known selection of 26 windows at pC >= .8 limits masking and does not provide independent validation; this assignment covers only the packet's 11 windows. An adverse title could be a minority B or U record rather than C. No particular hidden class is inferred for any record.

The existing measurement concerns SPY implication. Explicit harm, including a fatal crash or damaged facility, does not establish bearish SPY implication or a mistaken C label. Descriptive or economically non-directional text does not establish world calm. No market effects were inspected or inferred, and no thresholds were changed.

`session_offset` is a zero-based rank of observed news sessions, not elapsed time or a verified publication timestamp. Window comparisons use only that limited ordering. Repeated titles across windows do not supply independent corroboration; distinct records about the same event are not necessarily distinct events.

## Reading Decisions

- A damaged centrifuge plant and confirmed crash deaths are asserted completed harm. Nuclear-prevention pledges, deterrence aims, war contingencies, and cease-fire optimism are not achieved relief.
- Working with allies to down drones and acting to preempt an attack state purposes, not explicit successful interception or prevention. Conducting an operation to capture a suspect does not expressly confirm capture. A title that says a leader was captured and an attack foiled, by contrast, claims achieved mitigation; attribution is retained without automatically converting every reported statement into an unresolved plan.
- Fighting without full-scale war and no broader war for now explicitly limit conflict's extent. Likewise, not-yet retaliation bounds a particular response, not all hostilities. None of these establishes peace or permanent safety.
- A missile being assessed as not a game changer limits a strategic assessment, not observed damage. It is not automatically a bounded harm outcome or two distinct opposed developments. No record was forced into `mixed_developments` merely for a contrast within one capability or conflict; windows can juxtapose distinct adverse and mitigating content without assigning that tag to each constituent title.
- The substantive briefing about retaliation, continuing conflict, and no broader war is not a content-poor `generic_roundup`. No title was assigned that tag simply because it began with a briefing or in-brief template.
- Bare military disclosures, policy disagreements, and diplomatic agendas retain descriptive readings where no directional harm or mitigation is asserted. Unspecified warnings and concern about a policy stance do not acquire a specific adverse event from neighboring titles.
- The Russia-alignment question, Houthi maritime-threat assessment, and carrier-arrival title retain unclear-link caveats. They are not excluded: regional, domestic, policy, and humanitarian perspectives can legitimately belong to the broad discourse. Leadership deaths and the journalist's death remain explicit human harm without requiring a direct interstate-attack interpretation.

## Freeze And Verification

Interpretations were authored from the specified packet alone before checking any hidden labels or other readers; none was opened afterward. Local standard-library checks cover JSON structure, exact unique-record coverage, permitted tags, verbatim evidence substrings including Unicode, exact window coverage, and selected-record membership in each window. No parent integration validation or test suite is duplicated.

The manifest records SHA-256 digests of the packet, annotations, window readings, and this report. These hashes fix file identity for this exploratory version, not interpretation validity. The manifest also records `labels_seen: false`.
