.DEFAULT_GOAL := help

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

install: ## Install Python dependencies
	pip install -r requirements.txt

download: ## Download PDFs via download-pdfs.sh
	bash download-pdfs.sh

extract: ## Extract product images from downloaded PDFs
	python3 extract-images.py

test: ## Run the tests (needs pytest)
	python3 -m pytest

all: install download extract ## Full pipeline: install, download, extract

clean-images: ## Remove extracted images only
	rm -rf extracted-images

clean: clean-images ## Remove both PDFs and extracted images
	rm -rf downloaded-pdfs

.PHONY: help test install download extract all clean-images clean
