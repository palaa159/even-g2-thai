.PHONY: python-version build patch test check benchmark-blackwall webflasher webflasher-serve

WEBFLASHER_DIR := third_party/evenRealities-webflasher
TARGET_VERSION := $(shell cat patches/targets/CURRENT)
WEBFLASHER_UPGRADES := $(wildcard patches/webflasher_case_usb_upgrade_*_to_$(TARGET_VERSION).patch)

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
	@if [ -f "$(WEBFLASHER_DIR)/src/lib/localTempleFlashTargets.js" ]; then \
	  for upgrade in $(WEBFLASHER_UPGRADES); do \
	    if git -C "$(WEBFLASHER_DIR)" apply --check "../../$$upgrade" 2>/dev/null; then \
	      git -C "$(WEBFLASHER_DIR)" apply "../../$$upgrade" && echo "applied $$upgrade"; \
	      exit $$?; \
	    fi; \
	  done; \
	else \
	  git -C "$(WEBFLASHER_DIR)" checkout --detach c437fdf22b71c7e3c0b9de2b4669d8a4847ce919 && \
	  git -C "$(WEBFLASHER_DIR)" apply ../../patches/webflasher_case_usb_thai.patch && \
	  echo "applied patches/webflasher_case_usb_thai.patch"; \
	fi
	python3 tools/check_webflasher_pin.py

webflasher-serve: webflasher
	cd "$(WEBFLASHER_DIR)" && \
	if command -v npm >/dev/null 2>&1; then npm ci; \
	else echo "need npm on PATH to install the package-lock-pinned WebFlasher dependencies" >&2; exit 1; fi && \
	if command -v bun >/dev/null 2>&1; then bun run hardware; \
	else npm run hardware; fi
