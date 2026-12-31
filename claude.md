# Etienne Cabos - Family History Documentation

## Project Overview

This is a **genealogy documentation website** for Etienne Cabos (1737-1808), a French Huguenot whose life spanned France, Prussia, and the Netherlands. The site is written in **German** and built with **MkDocs** using the **Material theme**.

**Live site:** https://ccabos.github.io/Etienne/

## Technology Stack

- **Static Site Generator:** MkDocs
- **Theme:** mkdocs-material
- **Plugins:** glightbox (image lightbox), search (German)
- **Deployment:** GitHub Pages via GitHub Actions
- **Language:** German (de)

## Project Structure

```
├── docs/
│   ├── index.md              # Main narrative page
│   ├── zeitleiste.md         # Timeline
│   ├── stammbaum.md          # Family tree
│   ├── quellen.md            # Sources/bibliography
│   ├── dokumente/            # Historical document pages
│   │   ├── index.md          # Documents overview
│   │   └── *.md              # Individual document pages
│   └── images/               # Historical document images
│       └── thumbnails/       # Thumbnail images
├── mkdocs.yml                # MkDocs configuration
└── .github/workflows/
    └── deploy.yml            # GitHub Actions deployment
```

## Common Tasks

### Local Development
```bash
pip install mkdocs mkdocs-material mkdocs-glightbox
mkdocs serve                  # Start local server at http://127.0.0.1:8000
mkdocs build                  # Build static site to /site
```

### Adding New Content
- New document pages go in `docs/dokumente/`
- Images go in `docs/images/`
- Update `mkdocs.yml` nav section when adding pages
- Use German for all content

### Markdown Features Used
- Material theme grid cards for document galleries
- Admonitions for notes/warnings
- Mermaid diagrams (for family trees)
- Image lightbox via glightbox plugin

## Content Guidelines

- All content is in **German**
- Historical documents include transcriptions and context
- Use the established card layout for document thumbnails
- Link images to their detail pages using the grid cards pattern
- Maintain consistent naming: `dokumente/topic-name.md`

## Key Files

- `mkdocs.yml` - Site configuration, navigation, theme settings
- `docs/index.md` - Main narrative with the full family story
- `docs/stammbaum.md` - Family tree visualization
- `docs/zeitleiste.md` - Chronological timeline

## Notes

- This is a private genealogical documentation project
- The family history spans 1729-1810
- Key locations: Caussade (France), Stettin (Prussia), Rotterdam, Berlin

## Background Research (`forschung/`)

Separate from the book: transcribed parish registers, a person database and reports. Not published by MkDocs and not part of the PDF.

- Research results enter the book through two chapters: `docs/caussade.*.md` and `docs/netzwerk.*.md` (chart: `generate_network.py`, German and English); the full list of occupations is on `docs/berufe.*.md`
- When a register contradicts a book page, record it in `forschung/berichte/01_abweichungen-vom-buch.md` and correct the page (German and English) only after the user agrees
- File names with outdated years (`taufe-pierre-1740`, `1760-02-03-Jean cabos…jpg`, `1796-11-04-Tod Jean.jpg`) are kept on purpose so that links stay valid; the pages state the correct dates
- One folder per register section: images + `eintraege.yaml` (source of truth) + generated `lesefassung.md`
- Identity decisions live in `forschung/personen/personen.yaml`; never alter mentions to make them match
- After every change run `python3 forschung/werkzeuge/personendb.py bauen` and `python3 -m unittest discover -s forschung/werkzeuge`
- Conventions and workflow: `forschung/README.md`
