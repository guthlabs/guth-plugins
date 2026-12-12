# Experiment paper template

Use a fixed set of canonical, immutable run-card revisions. This template is a reporting structure, not evidence of execution, correctness, review, replication, or permission to publish. State unknowns rather than completing missing fields by inference.

1. **Title and abstract.** Identify the experiment and summarize only supported outcomes. An absent editorial abstract remains “Not supplied.”
2. **Question and method.** Cite each run's question, change, models, settings, and observation time; distinguish supplied editorial text from observations.
3. **Data card.** Give reported dataset IDs, hashes, sizes, licences and checks; missing values remain unknown. A hash is not proof of the dataset's eligibility or safety.
4. **Results.** Tabulate recorded metrics, counts and verdicts per run. Plot only recorded numeric metric values, grouped by identical metric key; show recorded confidence intervals only when the card reports them. No invented baseline, interval, causal claim or result. Mixed units, settings and populations are not automatically comparable.
5. **Failures and limits.** Include actual recorded failure examples, unknowns and the supplied limitations. Missing failure evidence is not a zero-failure result.
6. **Reproduce it and receipts.** Link locally bundled configs, scripts, data references and receipts supplied or named by the cards. Explicitly list missing or hash-mismatched references; do not claim reproducibility simply because a bundle exists.
7. **Provenance.** Record experiment and run IDs, source revisions, exact hashes of card bytes, compiler output manifest and verification instructions. Source revision is a source hash and is distinct from the card file hash. Verify the bundle after copying it.

The offline compiler generates Markdown and standalone HTML plus numeric SVG charts, local evidence copies, a SHA-256 manifest and a verifier. Editorial content is author-supplied and is not automatically fact-checked against cards. Publication, privacy, license, claim and replication review remain separate.

## Compile locally

```powershell
python <this skill>/scripts/compile_paper.py `
  --experiment EXPERIMENT_ID `
  --card E:/path/to/first-card-revision.json `
  --card E:/path/to/second-card-revision.json `
  --source-root $TILLY_LABS_ROOT `
  --editorial E:/path/to/editorial.json `
  --output E:/path/to/new-empty-bundle
python E:/path/to/new-empty-bundle/verify.py
```

Repeat `--card` for the selected revisions; each must carry the same experiment ID, a distinct run ID, and a valid canonical card revision hash. The compiler snapshots the exact input bytes and separately records their SHA-256. `--editorial` is optional; it is a JSON object with optional `title`, `abstract`, `method`, `limits` and `references` fields. `references` is an array of objects with `path`, optional `label`, and optional expected `sha256`. Editorial reference paths are relative to the editorial JSON. Card receipt paths use `--source-root` (or the card's directory if omitted). The output must be new or empty so that unrelated files cannot be mistaken for part of a compiled bundle.

The verifier checks the files listed in `manifest.json`, including cards, charts and successfully copied evidence. It does not authenticate the manifest or establish completeness, correctness, reproducibility, privacy or licensing. Missing references and hash mismatches appear explicitly in the paper and manifest. The bundle contains no inferred confidence interval; a recorded interval remains visible in the card's metrics.
