# Replication package entry points (see README.md). PYTHON: Python 3.14 (tested with 3.14.6) with requirements.txt.
PYTHON ?= python3
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: reproduce reproduce-prelim reproduce-full hashes human-check prompts clean

reproduce:        ## level 1: tables, number files and figures of the paper (and supplementary tables) from the shipped grades and labels
	$(PYTHON) reproduce.py

reproduce-prelim: ## level 1 plus the analyses of rounds 1-7 recomputed from their grades and labels
	$(PYTHON) reproduce.py --prelim

reproduce-full:   ## level 1 plus numbers8.py, which reads raw episodes (unpack the Zenodo archives into data/ first)
	$(PYTHON) reproduce.py --full

hashes:           ## the spec and bank SHA-256 values printed in the paper
	$(PYTHON) code/tools/check_hashes.py

human-check:      ## agreement of the author's hand labels and hand audit with the LLM labels and the grader
	$(PYTHON) code/human_check/score_c8.py

prompts:          ## regenerate code/labelling/PROMPTS.md from the labelling code
	$(PYTHON) code/labelling/dump_prompts.py

clean:
	rm -rf out
