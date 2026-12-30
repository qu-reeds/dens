# The docs toolchain, pinned as in .github/workflows/site.yml (change both together).
docs_with := "--with zensical==0.0.71"

# Build the site, serve it and rebuild on change
docs-serve:
   uv run --no-project -p 3.13 {{docs_with}} zensical serve

# A clean, strict build into site/
docs-build:
   uv run --no-project -p 3.13 {{docs_with}} zensical build --clean --strict

# The build, the site checks and the worked example
docs-check: docs-build
   uv run --no-project -p 3.13 python docs/scripts/check_site.py
   uv run --no-project -p 3.13 python docs/scripts/check_render.py
   uv run --no-project -p 3.13 python docs/scripts/check_example.py

# Open the pages changed since BASE in Chromium: checks, and screenshots in site-shots/
docs-look BASE="origin/master": docs-build
   uv run --no-project -p 3.13 --with playwright==1.56.0 python docs/scripts/look_pages.py --changed {{BASE}}
