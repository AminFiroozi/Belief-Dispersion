# News Sentiment Beyond the Mean

24-slide research discussion, dated 23 December 2026. The deck explains the
natural-headline transfer report with context from the neutral-heavy census,
controlled synthetic pilot, and earlier daily market results.

- [Browser presentation](output/presentation.html): self-contained, including
  speaker notes, slide selection, and full-size views of the original figures.
- [PDF slides](output/presentation.pdf): the same 24 slides for sharing.
- [Source fingerprints](output/manifest.json).

Open the HTML directly in a browser. Use the arrow buttons or arrow keys to
navigate, the information button for speaker notes, and click an appendix
figure to enlarge it. No server, internet connection, or external assets are
required. Report links on the source slide refer to files elsewhere in this
repository; sharing just the HTML preserves the deck and notes, not those files.
The PDF contains slide text and figures, without the interactive speaker notes.
This bundle does not contain a PowerPoint file.

## Content

Slides 1-8 establish the question and earlier evidence. Slides 9-20 explain
the natural-text sample, claim readings, counterpart failures, limitations,
and the next research decision. Slides 21-24 supply sample-size context,
original figures, and the source index.

Hypothetical distributions are explicitly illustrative. Counts refer to their
original sample units. Agent agreement is a reproducibility diagnostic rather
than validated accuracy. Existing corpus labels and financial results remain
unchanged. This presentation adds no new research experiment.

## Rebuild

```bash
node research/sentiment/presentations/neutrality_and_natural_headlines_v1/build.mjs
node research/sentiment/presentations/neutrality_and_natural_headlines_v1/render.mjs
node research/sentiment/presentations/neutrality_and_natural_headlines_v1/verify.mjs
```

The renderer uses existing local Google Chrome and Node's built-in DevTools
client, without installing packages. Browser sandbox restrictions may require
permission to launch Chrome locally. Rendering uses a new private profile,
closes its browser process, and stores review files under `.build/`. PDF
inspection also uses system Poppler. Source tables and comparison charts remain
HTML text and data rather than screenshots; the two original figures retain
their supplied PNG bytes. No template/session or bundled presentation runtime
was available, so the deliverables use browser slides and PDF.
