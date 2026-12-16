.PHONY: python-version build patch test check benchmark-blackwall webflasher webflasher-serve

WEBFLASHER_DIR := third_party/evenRealities-webflasher
# Upstream AM-Guru/evenRealities-webflasher 946d619 (2026-12-05) with its custom-firmware
# removal (0a94940) reverted and our Case-USB pins added by WEBFLASHER_PATCH.
WEBFLASHER_BASE := 946d619ddd25633956f41ffcfd81289a6746a8e8
WEBFLASHER_PATCH := patches/webflasher_case_usb_thai.patch

# Regeneration and tests pin fontTools 4.66.1, which needs Python 3.10+.
python-version:
	@python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || \
	  { echo "Python 3.10+ is required for patch regeneration and tests (found $$(python3 --version))" >&2; exit 1; }

build:
	./build_thai.sh

patch: python-version
	./build_thai.sh --update-patches

test: python-version build
	python3 -m unittest discover -s tests -v

check: build test

benchmark-blackwall: build
	@test -e third_party/blackwall/.git || git submodule update --init third_party/blackwall
	python3 tools/profile_thai_blackwall.py $(BLACKWALL_ARGS)

webflasher: build
	@test -e "$(WEBFLASHER_DIR)/.git" || git submodule update --init "$(WEBFLASHER_DIR)"
	@if [ "$$(git -C "$(WEBFLASHER_DIR)" rev-parse HEAD)" != "$(WEBFLASHER_BASE)" ]; then \
	  if [ -n "$$(git -C "$(WEBFLASHER_DIR)" status --porcelain)" ]; then \
	    git -C "$(WEBFLASHER_DIR)" stash push --include-untracked \
	      -m "even-g2-thai: WebFlasher changes before rebase onto $(WEBFLASHER_BASE)" && \
	    echo "stashed previous WebFlasher changes (git -C $(WEBFLASHER_DIR) stash list)"; \
	  fi; \
	  git -C "$(WEBFLASHER_DIR)" cat-file -e "$(WEBFLASHER_BASE)^{commit}" 2>/dev/null || \
	    git -C "$(WEBFLASHER_DIR)" fetch origin "$(WEBFLASHER_BASE)" || exit 1; \
	  git -C "$(WEBFLASHER_DIR)" checkout --detach "$(WEBFLASHER_BASE)" || exit 1; \
	fi
	@if git -C "$(WEBFLASHER_DIR)" apply --reverse --check ../../$(WEBFLASHER_PATCH) 2>/dev/null; then \
	  echo "already applied $(WEBFLASHER_PATCH)"; \
	elif [ -f "$(WEBFLASHER_DIR)/src/lib/localTempleFlashTargets.js" ]; then \
	  echo "WebFlasher has local edits on top of $(WEBFLASHER_PATCH); checking pins"; \
	else \
	  git -C "$(WEBFLASHER_DIR)" apply ../../$(WEBFLASHER_PATCH) && echo "applied $(WEBFLASHER_PATCH)"; \
	fi
	python3 tools/check_webflasher_pin.py

webflasher-serve: webflasher
	cd "$(WEBFLASHER_DIR)" && \
	if command -v npm >/dev/null 2>&1; then npm ci; \
	else echo "need npm on PATH to install the package-lock-pinned WebFlasher dependencies" >&2; exit 1; fi && \
	if command -v bun >/dev/null 2>&1; then bun run hardware; \
	else npm run hardware; fi
