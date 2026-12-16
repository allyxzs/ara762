.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara762 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara762 demo

grafico:
	./bin/ara762 grafico assets/grafico.svg

serve:
	./bin/ara762 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara762 grafico /tmp/ara762-grafico-check.svg
	diff assets/grafico.svg /tmp/ara762-grafico-check.svg
	./bin/ara762 demo > /dev/null
	./bin/ara762 auditar exemplo/eventos.json > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
