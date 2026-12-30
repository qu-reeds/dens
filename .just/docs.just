# Share the locked toolchain with .github/workflows/site.yml.
docs_with := "--with-requirements docs/requirements.txt"

# Draw the annotation fragments from cases/ into docs/generated/
docs-annotations:
   uv run --no-project -p 3.13 python docs/scripts/build_annotations.py

# Build the site, serve it and rebuild on change
docs-serve: docs-annotations
   uv run --no-project -p 3.13 {{docs_with}} zensical serve

# A clean, strict build into site/
docs-build: docs-annotations
   uv run --no-project -p 3.13 {{docs_with}} zensical build --clean --strict

# The build, the site checks and the worked example
docs-check: docs-build
   uv run --no-project -p 3.13 python docs/scripts/check_site.py
   uv run --no-project -p 3.13 python docs/scripts/check_render.py
   uv run --no-project -p 3.13 python docs/scripts/check_prose.py
   uv run --no-project -p 3.13 python docs/scripts/check_annotations.py
   uv run --no-project -p 3.13 python docs/scripts/check_example.py

# Open the pages changed since BASE in Chromium: checks, and screenshots in site-shots/
docs-look BASE="origin/master": docs-build
   uv run --no-project -p 3.13 --with playwright==1.56.0 python docs/scripts/look_pages.py --changed {{BASE}}
