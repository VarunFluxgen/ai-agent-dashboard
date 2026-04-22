# Copied from ai_agent backend - modal executor for secure code execution
import base64
import json
import logging
import os
import re
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import modal
from langchain_core.tools import tool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Programmatic Tool Calling - Marker patterns
# These markers are written by tools.py in sandbox and intercepted here
TOOL_REQUEST_START = "@@TOOL_REQUEST@@"
TOOL_REQUEST_END = "@@END_TOOL_REQUEST@@"
TOOL_REQUEST_PATTERN = re.compile(
    rf'{re.escape(TOOL_REQUEST_START)}\n(.*?)\n{re.escape(TOOL_REQUEST_END)}',
    re.DOTALL
)

if os.getenv('MODAL_TOKEN_ID') and os.getenv('MODAL_TOKEN_SECRET'):
    os.environ['MODAL_TOKEN_ID'] = os.getenv('MODAL_TOKEN_ID')
    os.environ['MODAL_TOKEN_SECRET'] = os.getenv('MODAL_TOKEN_SECRET')
    logger.info("Modal credentials configured from environment")
else:
    logger.warning("Modal credentials not found in environment")

# Modal sandbox configuration constants
SANDBOX_TIMEOUT = 600  # 10 minutes maximum lifetime
SANDBOX_IDLE_TIMEOUT = 300  # 5 minutes idle timeout
EXEC_TIMEOUT = 120  # 2 minutes per command execution
MAX_RETRY_ATTEMPTS = 2  # Number of retries on sandbox failure
TOKEN_REFRESH_THRESHOLD_MINUTES = 10  # Only update tokens if expiring within this window

SCRIPTS_DIR = Path(__file__).parent.parent.parent / "scripts"

# =============================================================================
# Persistent REPL Driver (with Checkpoint/Restore for Re-execution Safety)
# =============================================================================
REPL_DRIVER = r'''
import json
import os
import signal
import sys
import traceback
import copy
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO

# Make sandbox scripts importable without explicit sys.path manipulation in user code
sys.path.insert(0, '/root/scripts')

_EXEC_TIMEOUT = 120

def _timeout_handler(signum, frame):
    raise TimeoutError(f"Code execution timed out after {_EXEC_TIMEOUT}s")

signal.signal(signal.SIGALRM, _timeout_handler)

# Persistent namespace — variables, imports, and state carry over between executions
_globals = {"__builtins__": __builtins__}
# Checkpoint for rollback on re-execution failure (prevents variable corruption)
_checkpoint = None

# Signal readiness to client (handshake)
print(json.dumps({"status": "ready"}), flush=True)

while True:
    try:
        line = sys.stdin.readline()
        if not line:
            break  # EOF — client closed stdin

        command = json.loads(line.strip())
        code = command.get("code")
        timeout = command.get("timeout", _EXEC_TIMEOUT)
        is_reexecution = command.get("is_reexecution", False)

        if code is None:
            print(json.dumps({"stdout": "", "stderr": "No code provided", "returncode": 1}), flush=True)
            continue

        stdout_cap = StringIO()
        stderr_cap = StringIO()
        returncode = 0

        # If this is a re-execution and we have a checkpoint, create a snapshot
        # We don't restore here - only on failure. This allows variables to be updated on success.
        checkpoint_snapshot = None
        if is_reexecution and _checkpoint is not None:
            try:
                # Deep copy checkpoint so we can restore if needed
                checkpoint_snapshot = copy.deepcopy(_checkpoint)
            except Exception:
                # If checkpoint copy fails, proceed without rollback capability
                pass

        signal.alarm(timeout)
        execution_succeeded = False
        try:
            with redirect_stdout(stdout_cap), redirect_stderr(stderr_cap):
                exec(compile(code, "<sandbox>", "exec"), _globals)
            execution_succeeded = True

            # If execution succeeded and this was NOT a re-execution, update checkpoint
            if not is_reexecution:
                try:
                    # Checkpoint only user-defined variables (exclude builtins and system modules)
                    _checkpoint = {
                        k: copy.deepcopy(v) for k, v in _globals.items()
                        if not k.startswith('_') and k not in [
                            '__builtins__', 'json', 'os', 'signal', 'sys', 'traceback',
                            'copy', 'redirect_stdout', 'redirect_stderr', 'StringIO'
                        ] and not callable(getattr(v, '__module__', None))
                    }
                except Exception:
                    # If checkpoint creation fails, continue without checkpoint
                    _checkpoint = None

        except TimeoutError as e:
            stderr_cap.write(str(e))
            returncode = 1
        except SystemExit as e:
            if e.code:
                stderr_cap.write(f"SystemExit: {e}")
                returncode = int(e.code) if isinstance(e.code, int) else 1
        except Exception:
            stderr_cap.write(traceback.format_exc())
            returncode = 1
        finally:
            signal.alarm(0)

            # If re-execution failed and we have a checkpoint, restore it
            if is_reexecution and not execution_succeeded and checkpoint_snapshot is not None:
                try:
                    # Restore variables to state before re-execution
                    for k in list(_globals.keys()):
                        if k not in ['__builtins__', 'json', 'os', 'signal', 'sys', 'traceback', 'copy', 'redirect_stdout', 'redirect_stderr', 'StringIO'] and not k.startswith('_'):
                            if k in checkpoint_snapshot:
                                _globals[k] = checkpoint_snapshot[k]
                            else:
                                # Variable was created during failed re-execution, remove it
                                del _globals[k]
                except Exception:
                    # If restore fails, variables may be corrupted but we can't recover
                    pass

        print(json.dumps({
            "stdout": stdout_cap.getvalue(),
            "stderr": stderr_cap.getvalue(),
            "returncode": returncode
        }), flush=True)

    except json.JSONDecodeError as e:
        print(json.dumps({"stdout": "", "stderr": f"Invalid JSON command: {e}", "returncode": 1}), flush=True)
    except Exception as e:
        try:
            print(json.dumps({"stdout": "", "stderr": f"REPL internal error: {e}", "returncode": 1}), flush=True)
        except Exception:
            pass  # If stdout is broken, client will detect EOF
'''

# Module-level caches for Modal app and image (avoid repeated lookups)
_modal_app: Optional[modal.App] = None
_modal_image: Optional[modal.Image] = None


def get_modal_image():
    """Get or create the Modal image with scripts baked in."""
    global _modal_image
    if _modal_image is None:
        _modal_image = (
            modal.Image.debian_slim(python_version="3.11")
            .pip_install(
                "pandas==2.2.3",
                "numpy==2.2.1",
                "matplotlib==3.9.3",
                "requests==2.32.3",
                "seaborn==0.13.2",
                "scipy==1.14.1",
            )
            .run_commands("mkdir -p /root/scripts")
            .add_local_dir(str(SCRIPTS_DIR), remote_path="/root/scripts")
        )
        logger.info("Modal image created with baked-in scripts")
    return _modal_image


def get_modal_app():
    global _modal_app
    if _modal_app is not None:
        return _modal_app
    try:
        _modal_app = modal.App.lookup("ai-agent-dashboard-executor", create_if_missing=True)
    except Exception:
        _modal_app = modal.App("ai-agent-dashboard-executor")
    return _modal_app


class CodeExecutionInput(BaseModel):
    code: str = Field(description="Python code to execute")
    session_id: str = Field(default="default", description="Session ID for variable persistence")


class SandboxInfo:
    """Tracks a Modal sandbox instance and its persistent REPL process."""

    def __init__(self, sandbox, sandbox_id: str):
        self.sandbox = sandbox
        self.sandbox_id = sandbox_id
        self.created_at = time.time()
        self.last_used = time.time()
        self.execution_count = 0
        self.last_token_sync = 0.0
        self.synced_token_hash = ""
        self.repl_process = None
        self.repl_writer = None
        self.repl_reader = None

    def mark_used(self):
        self.last_used = time.time()
        self.execution_count += 1

    @property
    def has_repl(self) -> bool:
        """Check if the REPL process is set up."""
        return self.repl_process is not None and self.repl_writer is not None


class ModalCodeExecutor:

    def __init__(self):
        """Initialize Modal code executor."""
        self._session_sandboxes: Dict[str, SandboxInfo] = {}
        self._max_sandboxes = 50
        self._sandbox_lock = threading.RLock()
        self._warmup_events: Dict[str, threading.Event] = {}
        logger.info("ModalCodeExecutor initialized (persistent REPL mode)")

    def _is_sandbox_healthy(self, sandbox_info: SandboxInfo) -> bool:
        """Check if a sandbox is still valid using local time tracking."""
        if sandbox_info is None or sandbox_info.sandbox is None:
            return False

        age = time.time() - sandbox_info.created_at
        if age > (SANDBOX_TIMEOUT - 60):
            logger.warning(f"Sandbox {sandbox_info.sandbox_id} age {age:.0f}s approaching timeout, will recreate")
            return False

        idle_time = time.time() - sandbox_info.last_used
        if idle_time > (SANDBOX_IDLE_TIMEOUT - 30):
            logger.warning(f"Sandbox {sandbox_info.sandbox_id} idle {idle_time:.0f}s approaching idle timeout, will recreate")
            return False

        if not sandbox_info.has_repl:
            logger.warning(f"Sandbox {sandbox_info.sandbox_id} has no REPL process, will recreate")
            return False

        return True

    def _invalidate_sandbox(self, session_id: str):
        """Safely terminate and remove a session's sandbox and REPL process."""
        if session_id in self._session_sandboxes:
            sandbox_info = self._session_sandboxes[session_id]
            if sandbox_info.repl_writer:
                try:
                    sandbox_info.repl_writer.write_eof()
                except Exception:
                    pass
            sandbox_info.repl_process = None
            sandbox_info.repl_writer = None
            sandbox_info.repl_reader = None
            if sandbox_info.sandbox:
                try:
                    sandbox_info.sandbox.terminate()
                except Exception as e:
                    logger.debug(f"Error terminating sandbox for {session_id}: {e}")
            del self._session_sandboxes[session_id]
            logger.debug(f"Invalidated sandbox for session {session_id}")

    def _get_or_create_sandbox(self, session_id: str):
        """Get existing sandbox for session or create a new one with persistent REPL."""
        with self._sandbox_lock:
            if session_id in self._session_sandboxes:
                sandbox_info = self._session_sandboxes[session_id]
                if self._is_sandbox_healthy(sandbox_info):
                    sandbox_info.mark_used()
                    logger.info(f"Reusing sandbox for session {session_id}")
                    return sandbox_info.sandbox
                else:
                    self._invalidate_sandbox(session_id)

        try:
            app = get_modal_app()
            image = get_modal_image()

            logger.info(f"Creating new Modal sandbox for session {session_id}...")
            sandbox = modal.Sandbox.create(
                image=image,
                timeout=SANDBOX_TIMEOUT,
                idle_timeout=SANDBOX_IDLE_TIMEOUT,
                app=app,
            )

            sandbox_info = SandboxInfo(sandbox, sandbox.object_id)
            self._session_sandboxes[session_id] = sandbox_info

            self._start_repl(session_id)
            logger.info(f"Created Modal sandbox with REPL for session {session_id}")
            return sandbox

        except Exception as e:
            logger.error(f"Failed to create sandbox for {session_id}: {e}")
            self._invalidate_sandbox(session_id)
            raise

    def _start_repl(self, session_id: str):
        """Launch the persistent Python REPL process inside the sandbox."""
        sandbox_info = self._session_sandboxes.get(session_id)
        if not sandbox_info:
            raise RuntimeError(f"No sandbox for session {session_id}")

        sandbox = sandbox_info.sandbox

        process = sandbox.exec(
            "python", "-u", "-c", REPL_DRIVER,
            timeout=SANDBOX_TIMEOUT,
            bufsize=1,
        )

        sandbox_info.repl_process = process
        sandbox_info.repl_writer = process.stdin
        sandbox_info.repl_reader = iter(process.stdout)

        try:
            ready_line = next(sandbox_info.repl_reader)
            ready_msg = json.loads(ready_line)
            if ready_msg.get("status") != "ready":
                raise RuntimeError(f"REPL startup failed: {ready_msg}")
            logger.info(f"Persistent REPL started for session {session_id}")
        except StopIteration:
            raise RuntimeError("REPL process exited immediately")

    def _execute_via_repl(self, session_id: str, code: str, timeout: int = EXEC_TIMEOUT, is_reexecution: bool = False) -> Dict[str, Any]:
        """Send code to the persistent REPL and return the result."""
        sandbox_info = self._session_sandboxes.get(session_id)
        if not sandbox_info or not sandbox_info.has_repl:
            raise RuntimeError(f"No REPL process available for session {session_id}")

        command = json.dumps({"code": code, "timeout": timeout, "is_reexecution": is_reexecution})
        sandbox_info.repl_writer.write(command + "\n")
        sandbox_info.repl_writer.drain()

        try:
            response_line = next(sandbox_info.repl_reader)
            if isinstance(response_line, bytes):
                response_line = response_line.decode('utf-8', errors='replace')
            return json.loads(response_line)
        except StopIteration:
            raise RuntimeError("REPL process terminated")
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Invalid REPL response: {e}")

    def execute(self, code: str, session_id: str = "default") -> Dict[str, Any]:
        """
        Execute Python code in a session-specific Modal sandbox.

        Args:
            code: Python code to execute
            session_id: Session identifier

        Returns:
            Dict with 'success', 'output', 'error'
        """
        try:
            self._get_or_create_sandbox(session_id)
            repl_result = self._execute_via_repl(session_id, code)

            success = repl_result.get('returncode', 1) == 0
            return {
                'success': success,
                'output': repl_result.get('stdout', '') if success else None,
                'error': repl_result.get('stderr', '') if not success else None,
                'session_id': session_id
            }

        except Exception as e:
            logger.error(f"Execution error: {e}", exc_info=True)
            return {
                'success': False,
                'output': None,
                'error': str(e),
                'session_id': session_id
            }

    def cleanup_session(self, session_id: str = None):
        """Clean up sandbox resources for a session."""
        if session_id:
            self._invalidate_sandbox(session_id)
        else:
            session_ids = list(self._session_sandboxes.keys())
            for sid in session_ids:
                self._invalidate_sandbox(sid)


_executor: Optional[ModalCodeExecutor] = None


def get_modal_executor() -> ModalCodeExecutor:
    global _executor
    if _executor is None:
        _executor = ModalCodeExecutor()
    return _executor


@tool(args_schema=CodeExecutionInput)
def execute_code(code: str, session_id: str = "default") -> dict:
    """
    Execute Python code in secure Modal sandbox.

    Args:
        code: Python code to execute
        session_id: Session identifier

    Returns:
        Dict with 'success', 'output', 'error', 'session_id'
    """
    executor = get_modal_executor()
    return executor.execute(code, session_id)
