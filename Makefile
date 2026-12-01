PYTHON ?= python3
SKILL := .agents/skills/anato-master
PROJECT ?= proyectos/Joemi_V01
CLIENT ?= joemi
THEME ?= Tracto iliotibial
MB ?= 75
ANATO := $(PYTHON) $(SKILL)/scripts/anato.py
STUDIO := $(PYTHON) $(SKILL)/scripts/studio.py
PLANNER := $(PYTHON) $(SKILL)/scripts/planner.py
QUALITY := $(PYTHON) $(SKILL)/scripts/quality.py
PREPRODUCE := $(PYTHON) $(SKILL)/scripts/preproduce.py
PORTFOLIO := $(PYTHON) $(SKILL)/scripts/portfolio.py
ORCHESTRATOR := $(PYTHON) $(SKILL)/scripts/orchestrator.py
SYNCAV := $(PYTHON) $(SKILL)/scripts/syncav.py
RUN_ARGS ?=
WORKSPACE ?= proyectos/gestion
ARGS ?= status
SEGUNDOS ?= 12
CATALOGO ?=
PALABRAS ?=
PREP_ARGS = --segundos "$(SEGUNDOS)" $(if $(CATALOGO),--catalogo "$(CATALOGO)") $(if $(PALABRAS),--palabras "$(PALABRAS)")
FICHA ?= originales/correccion.json

.PHONY: help install test benchmark portfolio run run-status sync-check sync-apply sync-mix init prepare prepare-apply preflight masks masks-detail plan plan-apply record compose render samples evidence build audit compress
help:
	@echo "make install | test | benchmark | portfolio | run | run-status | sync-check | sync-apply | sync-mix | init | prepare | prepare-apply | preflight | masks | masks-detail | plan | plan-apply | record | compose | render | samples | evidence | build | audit | compress"
	@echo "Configurar PROJECT, CLIENT, THEME, MB y PYTHON si corresponde."
install:
	$(PYTHON) -m pip install -r $(SKILL)/requirements.txt
test:
	cd $(SKILL) && $(PYTHON) -m unittest discover -s tests -v
init:
	$(ANATO) init "$(PROJECT)" --cliente "$(CLIENT)" --tema "$(THEME)"
prepare:
	$(PREPRODUCE) "$(PROJECT)" $(PREP_ARGS)
prepare-apply:
	$(PREPRODUCE) "$(PROJECT)" $(PREP_ARGS) --apply
preflight:
	$(ANATO) preflight "$(PROJECT)"
masks:
	$(STUDIO) masks "$(PROJECT)"
masks-detail:
	$(QUALITY) masks "$(PROJECT)"
plan:
	$(PLANNER) "$(PROJECT)"
plan-apply:
	$(PLANNER) "$(PROJECT)" --apply
record:
	$(QUALITY) record "$(PROJECT)" --ficha "$(FICHA)"
compose:
	$(STUDIO) compose "$(PROJECT)"
render:
	$(ANATO) render "$(PROJECT)"
samples:
	$(ANATO) samples "$(PROJECT)"
evidence:
	$(ANATO) evidence "$(PROJECT)"
build:
	$(ANATO) preflight "$(PROJECT)"
	$(STUDIO) masks "$(PROJECT)"
	$(QUALITY) masks "$(PROJECT)"
	@if test -f "$(PROJECT)/planes.json"; then $(PLANNER) "$(PROJECT)" --apply; fi
	$(STUDIO) compose "$(PROJECT)"
	$(ANATO) render "$(PROJECT)"
	$(ANATO) samples "$(PROJECT)"
	$(ANATO) evidence "$(PROJECT)"
audit:
	$(ANATO) audit "$(PROJECT)"
compress:
	$(STUDIO) compress "$(PROJECT)" --mb "$(MB)"

portfolio:
	$(PORTFOLIO) "$(WORKSPACE)" $(ARGS)

run:
	$(ORCHESTRATOR) "$(PROJECT)" $(RUN_ARGS)
run-status:
	$(ORCHESTRATOR) "$(PROJECT)" --status

sync-check:
	$(SYNCAV) "$(PROJECT)" check
sync-apply:
	$(SYNCAV) "$(PROJECT)" apply
sync-mix:
	$(SYNCAV) "$(PROJECT)" mix

benchmark:
	cd $(SKILL) && $(PYTHON) tests/benchmark_frames.py --frames 240 --repeats 3
