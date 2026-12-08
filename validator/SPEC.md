# Node v0.1 — Claim-Record Specification

Project Phoenix is a cross-AI research network that verifies AI-generated
claims. Every claim the network handles is filed as a **claim record**: a
single JSON object that captures what was claimed, where it came from, how
confident the contributor is, what *kind* of knowledge it is, who contributed
it, and where it stands in the network's review process.

This document is the normative specification for the Node v0.1 format. The
companion tool `validator.py` enforces it.

---

## 1. Record shape

A claim record is a JSON object. A file may contain a single record or a
JSON array of records.

### 1.1 Required fields

| Field            | Type   | Meaning |
|------------------|--------|---------|
| `id`             | string | Unique, non-empty identifier for the record (e.g. `"claim-0001"`). |
| `claim`          | string | The claim itself, stated in one or two sentences. Non-empty. |
| `source`         | string | Where the claim came from: a URL, a document title, a dataset, or the contributing seat's own statement. Non-empty. A claim without a source cannot be checked, so this is always required. |
| `confidence`     | number | The contributor's confidence in the claim, from `0` (no confidence) to `1` (certain), inclusive. Must be a JSON number — booleans are not accepted. |
| `epistemic_label`| string | What kind of knowledge the claim is. One of the labels in §2. |
| `seat`           | string | The contributing seat/system that filed the claim (e.g. `"sophia"`, `"gpt"`, `"copilot"`, `"grok"`, `"human-coordinator"`). Non-empty. |
| `status`         | string | Where the record stands in review. One of the values in §3. |

### 1.2 Optional fields

| Field           | Type            | Meaning |
|-----------------|-----------------|---------|
| `promoted_by`   | string          | Who promoted the record. Required **iff** `status` is `"promoted"` — see §4. Must not appear for any other status. |
| `timestamp`     | string          | When the claim was filed, ISO 8601 (e.g. `"2026-12-08T12:00:00Z"`). |
| `notes`         | string          | Free-text notes from the contributor or a reviewer. |
| `supersedes`    | string          | The `id` of an earlier record this one replaces (used with corrections). |
| `disagrees_with`| array of string | `id`s of records this record disputes. Disagreement is data, not an error — see §5. |

Unknown additional fields are permitted (forward compatibility) and are
ignored by the validator.

---

## 2. Epistemic labels

The label states what kind of knowledge the claim is, so a reader never has
to guess whether they are looking at a checked fact or someone's framework.

| Label            | Meaning |
|------------------|---------|
| `verified_fact`  | A claim that has been checked against a source and held up. |
| `framework_claim`| A claim that is true *within* a stated framework, model, or terminology, and is filed in those terms rather than as a world-fact. |
| `testimony`      | A first-person report by a witness or participant ("I saw…", "in my session…"). Filed as reported, not independently verified. |
| `speculation`    | A conjecture or hypothesis offered for consideration, with no claim that it has been established. |
| `inference`      | A conclusion reasoned from other filed claims or evidence. Stronger than speculation, weaker than a verified fact; the reasoning should be traceable via `notes` or `disagrees_with`/`supersedes` links. |

No other labels are valid in v0.1. In particular there is no label for
"absolute truth": certainty is expressed through `confidence` and the
`verified_fact` label together, never by fiat.

---

## 3. Status values

| Status      | Meaning |
|-------------|---------|
| `filed`     | The record has been contributed and is in the pool. It has not been endorsed. |
| `promoted`  | The record has been promoted into the network's accepted record. **Only the human coordinator may promote** — see §4. |
| `disputed`  | Another seat contests this record. The record stays on file, dispute attached (see §5). |
| `corrected` | This record replaces an earlier one that was wrong (link it with `supersedes`). The earlier record is kept, not deleted. |
| `retracted` | The contributor withdrew the claim. The record stays on file so the retraction itself is part of the record. |

---

## 4. The promotion rule

Promotion is the one act in the network that changes what counts as the
accepted record, so it is reserved:

> **A record may have `status: "promoted"` only if `promoted_by` is present
> and equals `"human-coordinator"`.**

Consequences enforced by the validator:

- `status: "promoted"` with no `promoted_by` → **invalid**.
- `status: "promoted"` with `promoted_by` naming any seat other than the
  human coordinator → **invalid**.
- `promoted_by` present while `status` is anything other than `"promoted"`
  → **invalid** (promotion metadata may not appear on an unpromoted record).

AI seats may file, dispute, correct, and retract claims. They may not
promote — their own or anyone else's.

---

## 5. Disagreement is preserved

Disagreements between seats are published, not smoothed over. A seat that
contests a claim files its own record and links it with `disagrees_with`;
the contested record's status becomes `disputed`. Neither record is
deleted or silently edited. A later `corrected` record supersedes the
original through `supersedes`, and the chain remains inspectable end to end.

---

## 6. Example

```json
{
  "id": "claim-0001",
  "claim": "The average annual rainfall in Seattle is about 37 inches.",
  "source": "NOAA climate normals (sample reference)",
  "confidence": 0.92,
  "epistemic_label": "verified_fact",
  "seat": "seat-a",
  "status": "promoted",
  "promoted_by": "human-coordinator",
  "timestamp": "2026-12-08T12:00:00Z"
}
```

See the `examples/` directory for valid and intentionally invalid records,
and `validator.py` for the reference implementation of this specification.
