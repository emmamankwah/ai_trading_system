# Build: install dependencies, run tests, run demo
python -m pip install -r requirements.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -m pytest -q
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -m examples.demo
