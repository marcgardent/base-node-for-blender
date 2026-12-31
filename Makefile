# make help lists the targets. BLENDER names the blender to run (default: blender on the PATH).
#
# The core of the language is this library's one dependency: the checkout CORE, the git submodule
# core/ (python/ for the package base_node, rust/ for the crate base-node, the path Cargo.toml gives).

CORE ?= core
BLENDER ?= blender
# The Blenders of the promised versions (`promised` in targets/blender.json), a space apart, for
# make test-promised: BLENDERS="/path/to/blender-5.2/blender /path/to/blender-5.3/blender"
BLENDERS ?= $(BLENDER)
PYTEST ?= pytest
DIST ?= dist
# The version of the core of the checkout CORE: that of its crate
CORE_VERSION ?= $(shell sed -n 's/^version = "\(.*\)"/\1/p' $(CORE)/rust/Cargo.toml)
# The version of this repository: that of stdlib/manifest.json
VERSION ?= $(shell sed -n 's/.*"stdlib_version": "\(.*\)".*/\1/p' stdlib/manifest.json)
export PYTHONPATH := $(abspath $(CORE)/python):$(abspath python)
BLENDER_RUN = $(BLENDER) --background --factory-startup --python-exit-code 1 --python
# The modules of the core the add-on embeds as lang/: those of its package base_node
CORE_PACKAGE = $(abspath $(CORE)/python/base_node)
LANG = __init__.py ast.py colors.py errors.py format.py header.py identifiers.py lexer.py names.py parser.py printer.py bny.py syntax.py places.py turn.py py.typed

.DEFAULT_GOAL := help
.PHONY: help test python-min test-python test-rust test-web test-blender test-promised test-libraries addon-lang extension backend names docs compare records-cases srt-check bump bump-check core release ci

help: ## List the targets
	@grep -hE '^[a-z-]+:.*## ' Makefile | awk -F':.*## ' '{printf "  make %-16s %s\n", $$1, $$2}'

core: ## Check out the core at the commit this repository pins (git submodule update --init)
	git submodule update --init core

test: python-min test-python test-rust test-web test-blender ## Every test but the third-party libraries

# The oldest Python pyproject.toml accepts
PYTHON_MIN ?= 3.10

python-min: ## Every tracked .py parses with the oldest Python pyproject.toml accepts (uv fetches it)
	uv run -q --no-project --python $(PYTHON_MIN) python -c "import ast, sys; [ast.parse(open(f).read(), f) for f in sys.argv[1:]]" $$(git ls-files '*.py')

test-python: ## Python library: Blender's nodes, the checker, the targets, the commands (pytest)
	$(PYTEST) -q python/tests

test-rust: ## Rust library (rust/): format, clippy, tests
	cd rust && cargo fmt --check && cargo clippy -q --all-targets -- -D warnings && cargo test -q

test-web: ## bn-view web component: clippy, tests
	cd web && cargo clippy -q --all-targets -- -D warnings && cargo test -q

addon-lang: ## Link the modules of the core into addon/lang/, which the add-on embeds
	mkdir -p addon/lang
	for m in $(LANG); do ln -sfn "$(CORE_PACKAGE)/$$m" "addon/lang/$$m"; done

test-blender: addon-lang ## Blender add-on tests, and the backend the reference reads checked against Blender
	$(BLENDER_RUN) addon/tests/test_extension.py
	$(BLENDER_RUN) addon/tests/test_bnl.py
	$(BLENDER_RUN) addon/tests/export_backend.py -- --check

test-promised: ## make test-blender and make test-libraries with each Blender of BLENDERS (the promised versions)
	@for b in $(BLENDERS); do \
	  echo "== $$b"; $(MAKE) --no-print-directory test-blender test-libraries BLENDER=$$b || exit 1; \
	done

test-libraries: addon-lang ## Third-party node group libraries, round-tripped (non-regression)
	$(BLENDER_RUN) addon/tests/test_libraries.py

srt-check: addon-lang ## Build examples/tutorials/srt_subtitles/srt_subtitles.bn in Blender and check it reads .srt files
	$(BLENDER_RUN) examples/srt_subtitles_check.py

extension: addon-lang ## Build the add-on .zip into DIST (default dist/)
	BLENDER=$(BLENDER) addon/build.sh $(DIST)

assets: addon-lang ## Write site/assets/<x.y>/ with each Blender of BLENDERS: the stdlib as a remote asset library (a .blend alone before Blender 5, which has none), its groups open in their editors, a thumbnail each (PIL)
	@for b in $(BLENDERS); do \
	  v=$$($$b --version | sed -nE '1s/^Blender ([0-9]+\.[0-9]+).*/\1/p'); echo "== $$b ($$v)"; \
	  $$b --background --factory-startup --python-exit-code 1 --python tools/stdlib_blend.py || exit 1; \
	  $$b --background --factory-startup site/assets/$$v/base-node-stdlib.blend --python-exit-code 1 \
	    --python tools/stdlib_previews.py -- render dist/previews/$$v || exit 1; \
	  python3 tools/stdlib_cards.py dist/previews/$$v || exit 1; \
	  $$b --background --factory-startup site/assets/$$v/base-node-stdlib.blend --python-exit-code 1 \
	    --python tools/stdlib_previews.py -- apply dist/previews/$$v || exit 1; \
	  if $$b --factory-startup --command help 2>/dev/null | grep -qw asset_listing; then \
	    $$b --factory-startup --command asset_listing generate site/assets/$$v || exit 1; \
	  else echo "Blender $$v has no remote asset library: site/assets/$$v/ is the .blend alone"; fi; \
	done

backend: addon-lang ## Write targets/backends/blender-<x.y>.json and blender-<x.y>/<module>.json from the Blender it runs (BLENDER=…), then its catalog targets/blender/<x.y>.json
	$(BLENDER_RUN) addon/tests/export_backend.py
	python3 -m base_node_blender.targets

names: ## Format FILES ("a.bn b.bn"), the inputs of Blender's nodes by name, without Blender
	python3 -m base_node_blender.cli fmt --names $(or $(FILES),$(error Say the files: make names FILES="a.bn b.bn"))

docs: ## Write the reference pages into site/reference/
	python3 -m base_node_blender.cli docs --core $(CORE)

compare: ## Write site/state-of-the-art-autumn-2026.html, site/sitemap.xml and robots.txt from site/compare/tools.toml and site/site.toml
	python3 tools/compare_page.py

records-cases: ## Write conformance/records/ from the Python library: each case lowered, its errors and its issues, which the Rust library checks it gives the same
	python3 tools/records_cases.py

bump: ## Write VERSION (x.y.z or x.y.z-rc.n) everywhere this repository writes its version, and CORE_VERSION (default: CORE's) where it says the core it needs; ARCHIVE=1 builds site/extensions/ again
	python3 tools/bump.py $(if $(filter command environment,$(firstword $(origin VERSION))),$(VERSION),$(error Say the version: make bump VERSION=x.y.z)) --core $(CORE_VERSION) $(if $(ARCHIVE),--archive)

bump-check: ## Every place holds the version of stdlib/manifest.json, and the core it needs is CORE's
	python3 tools/bump.py --check --core-dir $(CORE)

release: ## Tag main's head vVERSION and push the tag: the CI runs on it
	git fetch -q origin main
	git tag -a v$(VERSION) origin/main -m "base-node-for-blender $(VERSION)"
	git push origin v$(VERSION)

ci: ## Run the CI by hand on the pushed head of the current branch (BRANCH=…)
	gh workflow run ci.yml --ref $(or $(BRANCH),$(shell git branch --show-current))
