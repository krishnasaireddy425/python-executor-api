from flask import Flask, request, jsonify
import subprocess
import json
import tempfile
import os
import sys

app = Flask(__name__)

def validate_script(script):
    if not script or not isinstance(script, str):
        return False, "Script must be a non-empty string"
    
    if "def main()" not in script and "def main (" not in script:
        return False, "Script must contain a 'def main()' function"
    
    return True, None

def execute_script_safely(script):
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        script_path = f.name
        
        wrapper = f'''
import sys
import json
from io import StringIO
import signal
import resource
import os

os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'

try:
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
except Exception:
    pass

def timeout_handler(signum, frame):
    raise TimeoutError("Script execution timed out")

signal.signal(signal.SIGALRM, timeout_handler)
signal.alarm(10)

old_stdout = sys.stdout
sys.stdout = StringIO()

{script}

try:
    result = main()
    stdout_content = sys.stdout.getvalue()
    sys.stdout = old_stdout
    
    if not isinstance(result, dict):
        raise TypeError("main() must return a dictionary (JSON object), not " + type(result).__name__)
    
    json.dumps(result)
    
    print(json.dumps({{"result": result, "stdout": stdout_content}}))
except TypeError as e:
    sys.stdout = old_stdout
    print(json.dumps({{"error": str(e)}}))
except TimeoutError as e:
    sys.stdout = old_stdout
    print(json.dumps({{"error": "Script execution timed out"}}))
except Exception as e:
    sys.stdout = old_stdout
    print(json.dumps({{"error": str(e), "type": type(e).__name__}}))
finally:
    signal.alarm(0)
'''
        f.write(wrapper)
    
    try:
        result = subprocess.run(
            ['/usr/local/bin/python3', script_path],
            capture_output=True,
            text=True,
            timeout=15
        )
        
        os.unlink(script_path)
        
        if result.returncode != 0:
            if result.stdout and "timed out" in result.stdout.lower():
                return {"error": "Script execution timed out"}, 408
            return {
                "error": "Script execution failed",
                "stderr": result.stderr if result.stderr else "Unknown error",
                "returncode": result.returncode
            }, 400
        
        try:
            output = json.loads(result.stdout.strip())
            if "error" in output:
                return output, 400
            return output, 200
        except json.JSONDecodeError:
            return {
                "error": "Failed to parse execution result",
                "stdout": result.stdout,
                "stderr": result.stderr
            }, 500
            
    except subprocess.TimeoutExpired:
        os.unlink(script_path)
        return {"error": "Script execution timed out"}, 408
    except Exception as e:
        if os.path.exists(script_path):
            os.unlink(script_path)
        return {"error": f"Internal error: {str(e)}"}, 500

@app.route('/execute', methods=['POST'])
def execute():
    # API endpoint for executing Python scripts
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400
    
    data = request.get_json()
    
    if 'script' not in data:
        return jsonify({"error": "Missing 'script' field in request body"}), 400
    
    script = data['script']
    
    is_valid, error_msg = validate_script(script)
    if not is_valid:
        return jsonify({"error": error_msg}), 400
    
    result, status_code = execute_script_safely(script)
    return jsonify(result), status_code

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"}), 200

@app.route('/', methods=['GET'])
def root():
    return jsonify({
        "service": "Python Code Executor API",
        "endpoints": {
            "/execute": "POST - Execute Python script",
            "/health": "GET - Health check"
        }
    }), 200

if __name__ == '__main__':
    # Run Flask application
    app.run(host='0.0.0.0', port=8080)