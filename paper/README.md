# ConfigDrift IEEE Paper Directory

This directory contains the publication-ready IEEE-style manuscript, figures, tables, bibliography, and traceability documentation for the ConfigDrift research project.

## Contents

- `ConfigDrift_IEEE_Paper.tex` — Complete two-column IEEE conference LaTeX manuscript (`\documentclass[conference]{IEEEtran}`).
- `ConfigDrift_IEEE_Paper.pdf` — Compiled two-column IEEE-style PDF.
- `references.bib` — Verified BibTeX bibliography with DOIs.
- `figures/` — Nine publication-quality vector figures (`fig1`–`fig9`) in both `.svg` and `.pdf` formats.
- `tables/` — Standalone LaTeX source files (`table1`–`table7`) included or mirrored in the manuscript.
- `generate_figures.py` — Reproducible script that generates all 9 figures directly from `data/results/` and `data/outputs/`.
- `build_paper_pdf.py` — Script that renders the two-column IEEE HTML/CSS manuscript and compiles `ConfigDrift_IEEE_Paper.pdf` via headless Chrome when `pdflatex` is not installed.
- `EVIDENCE_TRACEABILITY.md` — Mapping of every quantitative and methodological claim to exact repository artifacts.
- `AUTHOR_DETAILS.md` — Author placeholder guide.

## Compiling with LaTeX (on a TeX Live / MacTeX system)

```bash
cd paper
pdflatex ConfigDrift_IEEE_Paper.tex
bibtex ConfigDrift_IEEE_Paper
pdflatex ConfigDrift_IEEE_Paper.tex
pdflatex ConfigDrift_IEEE_Paper.tex
```

## Regenerating Figures and PDF Locally

```bash
cd /Users/keerthiv.c/Desktop/config-divergence-study
.venv/bin/python paper/generate_figures.py
.venv/bin/python paper/build_paper_pdf.py
```

