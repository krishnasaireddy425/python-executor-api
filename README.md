# Python Code Executor API

API for running Python scripts in a sandboxed environment. Deployed on Google Cloud Run.

**Live URL:** https://python-executor-api-795068151992.us-central1.run.app

## Usage

Send a POST request with a script that has a `main()` function returning a dict:
```bash
curl -X POST https://python-executor-api-795068151992.us-central1.run.app/execute \
  -H "Content-Type: application/json" \
  -d '{"script": "def main():\n    return {\"hello\": \"world\"}"}'
```

Response:
```json
{"result": {"hello": "world"}, "stdout": ""}
```

## Examples

With numpy:
```bash
curl -X POST https://python-executor-api-795068151992.us-central1.run.app/execute \
  -H "Content-Type: application/json" \
  -d '{"script": "import numpy as np\n\ndef main():\n    return {\"mean\": float(np.array([1,2,3]).mean())}"}'
```

Response:
```json
{"result": {"mean": 2.0}, "stdout": ""}
```

With stdout:
```bash
curl -X POST https://python-executor-api-795068151992.us-central1.run.app/execute \
  -H "Content-Type: application/json" \
  -d '{"script": "def main():\n    print(\"test\")\n    return {\"done\": True}"}'
```

Response:
```json
{"result": {"done": true}, "stdout": "test\n"}
```

## Error Examples

Missing `main()`:
```bash
curl -X POST https://python-executor-api-795068151992.us-central1.run.app/execute \
  -H "Content-Type: application/json" \
  -d '{"script": "def test():\n    return {}"}'
```

Response:
```json
{"error": "Script must contain a 'def main()' function"}
```

Returning non-dict:
```bash
curl -X POST https://python-executor-api-795068151992.us-central1.run.app/execute \
  -H "Content-Type: application/json" \
  -d '{"script": "def main():\n    return \"string\""}'
```

Response:
```json
{"error": "main() must return a dictionary (JSON object), not str"}
```

## Local Run
```bash
docker build -t python-executor-api .
docker run -p 8080:8080 python-executor-api
```

## Tech

Python 3.11, Flask, Docker, Cloud Run. Supports pandas, numpy, os. Has resource limits and timeouts.