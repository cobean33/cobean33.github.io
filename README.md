# Portfolio website

Coby Velasquez's personal site. Static HTML and CSS with no build step.
It includes an analysis of public FDA recall records: code in `analysis/`, data in `data/`.

Preview from this folder, then open http://localhost:8600:

    python -m http.server 8600 --bind 127.0.0.1

GitHub Pages serves it from branch `main`, folder `/ (root)`.

Read `DESIGN.md` before changing anything, and run `python tools/check.py` before every commit.
