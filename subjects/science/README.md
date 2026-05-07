# Science

```
spec/
  playbook.md         pedagogy: 5-phase shape, misconceptions, indian context
  voice.md            voice on top of pipeline/voice_core.md
  cultural_context.md indian scenarios to draw from
  values.md           values woven through examples
  fingerprints.md     phrases unique to the source — never emit
  activities.md       substitute activities for canonical source experiments
corpus/               source PDFs (private; gitignored)
runs/                 per-chapter dossiers
```

To generate a chapter:

```
python -m pipeline.runtime.cli generate science <class> <chapter>
```

To build the n-gram index (after dropping PDFs into `corpus/`):

```
python -m pipeline.runtime.cli build-ngram-index science
```
