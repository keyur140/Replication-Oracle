# Shortcuts. RUN defaults to "main"; override with: make simulate RUN=pilot1
RUN ?= main
PY ?= python3

install:   ; $(PY) -m pip install -r requirements.lock
test:      ; $(PY) -m pytest -q tests
demo:      ; $(PY) oracle.py demo
validate:  ; $(PY) oracle.py validate
models:    ; $(PY) oracle.py list-remote-models
check:     ; $(PY) oracle.py check-models
CTRLS = CTRL_POS_asian_disease,CTRL_POS_sunk_cost,CTRL_NEG_placebo
pilot:     ; $(PY) oracle.py simulate --run pilot --only-targets $(CTRLS) --limit 60 && $(PY) oracle.py analyze --run pilot --only-targets $(CTRLS) && $(PY) oracle.py report --run pilot
explore:   ; $(PY) scripts/explore_controls.py --models $(MODELS) --n $(or $(N),60)   # EXPLORATORY real-model run on controls only, e.g. make explore MODELS=llama31_8b_local
probe:     ; $(PY) oracle.py probe --run $(RUN)
simulate:  ; $(PY) oracle.py simulate --run $(RUN)
robust:    ; $(PY) oracle.py simulate --run $(RUN) --robustness
analyze:   ; $(PY) oracle.py analyze --run $(RUN) && $(PY) oracle.py analyze --run $(RUN) --robustness
report:    ; $(PY) oracle.py report --run $(RUN)
freeze:    ; $(PY) oracle.py freeze --run $(RUN)
all: probe simulate robust analyze report
