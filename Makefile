JOBS ?= all

THIS := $(dir $(realpath $(lastword $(MAKEFILE_LIST))))

IMAGE ?= snitch-toolchain

.PHONY: default
default: fast

.PHONY: tests
tests: pytest filecheck

.PHONY: pytest
pytest:
	python -m pytest tests

.PHONY: filecheck
filecheck:
	lit -v tests/filecheck

.PHONY: artifact
artifact: fast all low_level_representation pipeline

.PHONY: fast
fast:
	snakemake --cores $(JOBS) --rerun-incomplete fast

.PHONY: all
all:
	snakemake --cores $(JOBS) --rerun-incomplete all

.PHONY: low_level_representation
low_level_representation:
	snakemake --cores $(JOBS) --rerun-incomplete low_level_representation

.PHONY: pipeline
pipeline:
	snakemake --cores $(JOBS) --rerun-incomplete pipeline

.PHONY: exp_micro
exp_micro:
	snakemake --cores $(JOBS) --rerun-incomplete exp_micro

.PHONY: exp_polynomial
exp_polynomial:
	snakemake --cores $(JOBS) --rerun-incomplete exp_polynomial

.PHONY: exp_macro
exp_macro:
	snakemake --cores $(JOBS) --rerun-incomplete exp_macro

.PHONY: exp
exp:
	snakemake --cores $(JOBS) --rerun-incomplete exp_micro exp_macro exp_polynomial

.PHONY: softmax_polynomial
softmax_polynomial:
	snakemake --cores $(JOBS) --rerun-incomplete softmax_polynomial

.PHONY: clean
clean:
	snakemake --delete-all-output --rerun-incomplete fast all pipeline low_level_representation exp_micro exp_macro exp_polynomial

.PHONY: docker-build
docker-build:
	@PLATFORM_FLAG="" ; \
	if [ "$$(uname -s)" = "Darwin" ]; then \
		PLATFORM_FLAG="--platform linux/amd64" ; \
	fi ; \
	docker build $$PLATFORM_FLAG -t $(IMAGE) -f docker/Dockerfile .

.PHONY: docker-run
docker-run:
	@PLATFORM_FLAG="" ; \
	if [ "$$(uname -s)" = "Darwin" ]; then \
		PLATFORM_FLAG="--platform linux/amd64" ; \
	fi ; \
	docker run $$PLATFORM_FLAG --rm -ti --volume $(CURDIR):/src $(IMAGE) $(or $(CMD),bash)
