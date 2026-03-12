from __future__ import annotations

import os
import shlex
import subprocess
from typing import Dict, List


class GuardedShellTool:
    def __init__(self, allowed_commands: List[str] | None = None):
        self.allowed_commands = set(
            allowed_commands
            or [
                "grep",
                "rg",
                "cat",
                "jq",
                "head",
                "tail",
                "ls",
                "find",
                "sed",
            ]
        )

    @staticmethod
    def _contains_shell_metacharacters(command: str) -> bool:
        return any(token in command for token in ("&&", "||", "|", ";", ">", "<", "$(", "`"))

    @staticmethod
    def _normalize_executable(value: str) -> str:
        return os.path.splitext(os.path.basename(value))[0].lower()

    def run(self, command: str) -> Dict[str, str | int]:
        if not command.strip():
            return {
                "returncode": 126,
                "stdout": "",
                "stderr": "Command cannot be empty.",
            }

        if self._contains_shell_metacharacters(command):
            return {
                "returncode": 126,
                "stdout": "",
                "stderr": "Command contains disallowed shell control operators.",
            }

        try:
            argv = shlex.split(command, posix=False)
        except ValueError as exc:
            return {
                "returncode": 126,
                "stdout": "",
                "stderr": f"Unable to parse command: {exc}",
            }

        if not argv:
            return {
                "returncode": 126,
                "stdout": "",
                "stderr": "Command cannot be empty.",
            }

        executable = self._normalize_executable(argv[0])
        if executable not in self.allowed_commands:
            return {
                "returncode": 126,
                "stdout": "",
                "stderr": "Command not allowed by shell policy.",
            }

        try:
            proc = subprocess.run(
                argv,
                shell=False,
                text=True,
                capture_output=True,
                timeout=20,
            )
        except subprocess.TimeoutExpired:
            return {
                "returncode": 124,
                "stdout": "",
                "stderr": "Command timed out.",
            }
        except OSError as exc:
            return {
                "returncode": 127,
                "stdout": "",
                "stderr": f"Command failed to start: {exc}",
            }

        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout[:12000],
            "stderr": proc.stderr[:4000],
        }
