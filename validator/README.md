# Phoenix Validator — Node v0.1 Claim-Record Validator

A small, dependency-free validator for **Node v0.1 claim records**, the
format [Project Phoenix](https://github.com/deeds144/Project-Phoenix) uses to
file AI-generated claims so they can be checked, disputed, and — only by the
human coordinator — promoted into the accepted record.

Every claim record carries:

- the **claim** itself and its **source**,
- a **confidence** score (0–1),
- an **epistemic label** (`verified_fact`, `framework_claim`, `testimony`,
  `speculation`, `inference`) so a reader always knows what kind of
  knowledge they are looking at,
- the contributing **seat**/system, and a review **status**.

Disagreements between seats are preserved as data (`disagrees_with`,
`disputed`), never smoothed over or silently deleted. And promotion — the
one act that changes what counts as the accepted record — is reserved to
the human coordinator. The validator enforces that rule.

The full format is specified in [`SPEC.md`](SPEC.md).

## Quick start

Requires Python 3; standard library only, nothing to install.

```bash
# Validate a file containing one claim record or a JSON list of records:
python3 validator.py my_claims.json

# See it work on the bundled examples (valid ones pass, invalid ones fail
# with reasons):
python3 validator.py --demo
```

Output is one PASS/FAIL line per record, with a reason for every failure.
Exit code is `0` when everything is valid, `1` otherwise — so the
validator drops straight into scripts and CI.

## Example record

```json
{
  "id": "claim-0001",
  "claim": "The average annual rainfall in Seattle is about 37 inches.",
  "source": "NOAA climate normals (sample reference)",
  "confidence": 0.92,
  "epistemic_label": "verified_fact",
  "seat": "seat-a",
  "status": "promoted",
  "promoted_by": "human-coordinator"
}
```

More examples — valid and intentionally invalid — live in `examples/`.

## Tests

```bash
python3 -m unittest test_validator -v
# or
python3 test_validator.py
```

The suite covers the bundled examples, every field rule, and the
promotion-authority rule.

## Why open

A verification method only earns trust if anyone can run it, inspect it,
and build on it. This validator is deliberately tiny and readable: the
spec is one page, the implementation is one file, and the tests double as
documentation. If the record format were closed, checking a claim would
mean trusting the checker — which is the problem Project Phoenix exists
to solve.

## License

MIT — see [`LICENSE`](LICENSE). Copyright Project Phoenix contributors.
