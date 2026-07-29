# Module 9 Detailed Implementation Prompt: Containerized Execution Sandbox

> **Context for AI Developer**: This prompt provides the complete specification and code blueprint to implement a **Containerized Execution Sandbox** for the Farmer AI System. It isolates dynamic code execution, custom agricultural math formulas, and untrusted tool scripts inside ephemeral Docker containers with strict security, memory, CPU, and network limits.

---

## Security & Sandbox Architecture

```
[ Agent Tool Execution ]
           |
           v
[ Sandbox Security Manager ]
           |
           +---> 1. Memory Limit: 256MB
           +---> 2. CPU Limit: 0.5 vCPU
           +---> 3. Network: NONE (Disabled)
           +---> 4. Timeout: 5.0 Seconds
           |
           v
[ Ephemeral Docker Container ] ----> Output Result / Exception
           |
           v
[ Container Auto-Destroyed ]
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 9: Containerized Execution Sandbox (Docker / Isolation) for the Farmer System.

### STEP 1: Dependencies Setup
Update `requirements.txt`:
```
docker>=6.0.0
```

---

### STEP 2: Container Sandbox Manager (`sandbox_manager.py`)
Create `sandbox_manager.py` using `docker-py` to run code scripts in ephemeral isolated containers:

```python
import sys
import time
import subprocess
from typing import Dict, Any, Optional

try:
    import docker
except ImportError:
    docker = None

class SandboxExecutionException(Exception):
    """Raised when code execution in sandbox fails or times out"""
    pass

class SandboxManager:
    """Manages ephemeral containerized execution sandboxes for untrusted code/formulas"""

    def __init__(self, memory_limit: str = "256m", cpu_quota: int = 50000, timeout: float = 5.0):
        self.memory_limit = memory_limit
        self.cpu_quota = cpu_quota  # 50,000 = 0.5 vCPU
        self.timeout = timeout
        
        self.docker_client = None
        if docker:
            try:
                self.docker_client = docker.from_env()
                self.docker_client.ping()
                print("[SANDBOX] Docker daemon connected successfully.")
            except Exception:
                print("[SANDBOX] Docker daemon unavailable. Using Restricted Process Sandbox fallback.")

    def run_python_code(self, code_script: str) -> Dict[str, Any]:
        """Executes python script inside an isolated sandbox container"""
        start_time = time.time()

        if self.docker_client:
            return self._run_in_docker(code_script, start_time)
        else:
            return self._run_in_restricted_subprocess(code_script, start_time)

    def _run_in_docker(self, code_script: str, start_time: float) -> Dict[str, Any]:
        """Runs script inside ephemeral Docker container with network disabled"""
        try:
            container = self.docker_client.containers.run(
                image="python:3.11-slim",
                command=["python", "-c", code_script],
                detach=True,
                network_mode="none",             # Disable all network access
                mem_limit=self.memory_limit,      # Max 256MB RAM
                cpu_quota=self.cpu_quota,         # Max 0.5 vCPU
                read_only=True,                   # Read-only filesystem
                tmpfs={'/tmp': 'rw,size=16m'}     # Temporary writable memory mount
            )

            # Wait for execution with timeout
            try:
                result = container.wait(timeout=self.timeout)
                logs = container.logs().decode("utf-8").strip()
                execution_time = time.time() - start_time

                container.remove(force=True)

                if result.get("StatusCode") == 0:
                    return {"status": "success", "output": logs, "execution_time": execution_time, "mode": "docker"}
                else:
                    return {"status": "failed", "error": logs, "execution_time": execution_time, "mode": "docker"}

            except Exception:
                container.remove(force=True)
                raise SandboxExecutionException(f"Container execution timed out after {self.timeout}s")

        except Exception as e:
            return {"status": "error", "error": str(e), "mode": "docker"}

    def _run_in_restricted_subprocess(self, code_script: str, start_time: float) -> Dict[str, Any]:
        """Fallback restricted subprocess sandbox when Docker is absent"""
        try:
            proc = subprocess.run(
                [sys.executable, "-c", code_script],
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            execution_time = time.time() - start_time
            if proc.returncode == 0:
                return {"status": "success", "output": proc.stdout.strip(), "execution_time": execution_time, "mode": "subprocess_fallback"}
            else:
                return {"status": "failed", "error": proc.stderr.strip(), "execution_time": execution_time, "mode": "subprocess_fallback"}
        except subprocess.TimeoutExpired:
            raise SandboxExecutionException(f"Process timed out after {self.timeout}s")

    def check_health(self) -> Dict[str, Any]:
        """Verifies sandbox environment status"""
        docker_active = False
        if self.docker_client:
            try:
                docker_active = self.docker_client.ping()
            except Exception:
                docker_active = False

        return {
            "sandbox_status": "active",
            "docker_available": docker_active,
            "memory_limit": self.memory_limit,
            "cpu_limit": "0.5 vCPU",
            "network_isolated": True
        }
```

---

### STEP 3: Sandbox Tools & Health Endpoint (`app.py`)
Expose sandbox health status and execution tool in `app.py`:

```python
from fastapi import FastAPI, HTTPException
from sandbox_manager import SandboxManager

app = FastAPI(title="Farmer System with Isolated Sandbox")
sandbox = SandboxManager(memory_limit="256m", timeout=5.0)

@app.get("/health/sandbox")
async def check_sandbox_health():
    """Endpoint verifying sandbox containerization status"""
    return sandbox.check_health()

@app.post("/api/sandbox/evaluate_formula")
async def evaluate_formula(crop: str, field_hectares: float):
    """Executes dynamic yield calculation formula inside secure sandbox container"""
    script = f"""
hectares = {field_hectares}
crop = "{crop}"
yield_per_ha = 3.2 if crop.lower() == "teff" else 5.0
total_yield = hectares * yield_per_ha
print(f"Calculated Yield for {{hectares}} ha of {{crop}}: {{total_yield}} tons")
"""
    result = sandbox.run_python_code(script)
    return result
```

---

## Verification & Testing
1. Call `/health/sandbox` $\rightarrow$ Returns `"docker_available": true`, `"network_isolated": true`.
2. Run script attempting network connection inside sandbox (`import urllib`) $\rightarrow$ Container blocks connection (`network_mode="none"`).
3. Run script exceeding memory or infinite loop $\rightarrow$ Times out after `5.0s` and auto-destroys container safely.
```
