PYTHON ?= python3
SRC_DIR ?= src
REQUIREMENTS ?= requirements.txt
STARS_DIR ?= stars
OUTPUT_DIR ?= site_output
TEMPLATES_DIR ?= templates

.PHONY: help install extract build new update watch watch-inotify clean

help:
	@echo "Usage: make <target> [VARIABLE=value]"
	@echo ""
	@echo "Targets:"
	@echo "  install          Install Python dependencies from $(REQUIREMENTS)"
	@echo "  extract          Extract a new artist dataset into $(STARS_DIR)"
	@echo "                   Usage: make extract ARTIST=\"소녀시대\""
	@echo "  build            Build the static site from $(STARS_DIR) into $(OUTPUT_DIR)"
	@echo "  new              Add a new artist and rebuild the site"
	@echo "                   Usage: make new ARTIST=\"소녀시대\""
	@echo "  update           Refresh all existing artist data and rebuild the site"
	@echo "  watch            Run the polling watcher for $(STARS_DIR)"
	@echo "  watch-inotify    Run the inotify watcher for $(STARS_DIR)"
	@echo "  clean            Remove generated files under $(OUTPUT_DIR)"

install:
	$(PYTHON) -m pip install -r $(REQUIREMENTS)

extract:
ifndef ARTIST
	$(error ARTIST variable is required. Example: make extract ARTIST="소녀시대")
endif
	$(PYTHON) $(SRC_DIR)/extractor.py "$(ARTIST)" $(STARS_DIR)

build:
	$(PYTHON) $(SRC_DIR)/builder.py $(STARS_DIR) $(OUTPUT_DIR) $(TEMPLATES_DIR)

new:
ifndef ARTIST
	$(error ARTIST variable is required. Example: make new ARTIST="소녀시대")
endif
	$(PYTHON) $(SRC_DIR)/build_site.py --new "$(ARTIST)"

update:
	$(PYTHON) $(SRC_DIR)/build_site.py --update

watch:
	$(PYTHON) $(SRC_DIR)/watch_and_build.py

watch-inotify:
	$(PYTHON) $(SRC_DIR)/watch_and_build_inotify.py

clean:
	rm -rf $(OUTPUT_DIR)/*
