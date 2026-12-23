import asyncio
import os
import shlex
import httpx
from typing import Dict, Any, List
from backend.agents.base_agent import BaseAgent

ALLOWED_GIT_SUBCOMMANDS = {
    "status", "diff", "log", "branch", "show", "rev-parse",
    "fetch", "pull", "push", "add", "commit", "checkout", "switch",
}


class GitAgent(BaseAgent):
    """
    Handles version control operations including AI auto-commits.
    Uses argv-based subprocess execution to avoid shell injection.
    """
    async def execute(self, command: str, *args, **kwargs) -> Dict[str, Any]:
        cwd = kwargs.get("cwd", ".")
        git_cmd = kwargs.get("git_cmd")
        if not git_cmd:
            cmd_lower = command.lower().strip()
            if "auto_commit" in cmd_lower or "auto commit" in cmd_lower:
                git_cmd = "auto_commit"
            elif "auto_push" in cmd_lower or "auto push" in cmd_lower:
                git_cmd = "auto_push"
            elif "push" in cmd_lower:
                git_cmd = "push"
            elif "pull" in cmd_lower:
                git_cmd = "pull"
            elif "diff" in cmd_lower:
                git_cmd = "diff"
            elif "log" in cmd_lower:
                git_cmd = "log"
            else:
                git_cmd = "status"

        api_key = kwargs.get("api_key", "")
        if api_key:
            provider = kwargs.get("provider") or ("gemini" if os.getenv("GEMINI_API_KEY") else "groq")
        elif os.getenv("GEMINI_API_KEY"):
            api_key = os.getenv("GEMINI_API_KEY", "")
            provider = "gemini"
        elif os.getenv("GROQ_API_KEY"):
            api_key = os.getenv("GROQ_API_KEY", "")
            provider = "groq"
        else:
            provider = "openai"

        try:
            if git_cmd == "auto_commit":
                rc, _, err = await self._run_git(["add", "."], cwd)
                if rc != 0:
                    return self._result(False, "", err, "git add .")

                _, diff_stdout, _ = await self._run_git(["diff", "--cached"], cwd)
                if not diff_stdout.strip():
                    return self._result(True, "No changes to commit.", "", "git status")

                prompt = (
                    "Write a concise, professional git commit message for the following diff. "
                    f"Only return the commit message, no markdown, no quotes.\n\n{diff_stdout[:3000]}"
                )
                commit_msg = await self._generate_llm_response(prompt, api_key, provider)
                if not commit_msg:
                    commit_msg = "Auto-commit: Updates applied."

                rc, commit_stdout, commit_stderr = await self._run_git(["commit", "-m", commit_msg], cwd)
                return self._result(
                    rc == 0,
                    f"Auto-commit successful: {commit_msg}\n\n{commit_stdout}" if rc == 0 else commit_stdout,
                    commit_stderr,
                    "git commit",
                )

            elif git_cmd == "auto_push":
                rc, stdout, stderr = await self._run_git(["push"], cwd)
                return self._result(rc == 0, f"Pushed successfully.\n{stdout}" if rc == 0 else stdout, stderr, "git push")

            else:
                try:
                    parts = shlex.split(git_cmd)
                except ValueError as e:
                    return self._result(False, "", f"Invalid git arguments: {e}", "")
                if not parts or parts[0] not in ALLOWED_GIT_SUBCOMMANDS:
                    return self._result(False, "", f"Git subcommand '{parts[0] if parts else ''}' is not allowed.", "")
                rc, stdout, stderr = await self._run_git(parts, cwd)
                return self._result(rc == 0, stdout, stderr, f"git {' '.join(parts)}")

        except Exception as e:
            return self._result(False, "", str(e), "")

    async def _run_git(self, args: List[str], cwd: str) -> tuple[int, str, str]:
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        proc = await asyncio.create_subprocess_exec(
            "git", *args,
            cwd=cwd,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=15.0)
            return proc.returncode or 0, stdout.decode(errors="replace"), stderr.decode(errors="replace")
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            return -1, "", "git command timed out"

    async def _generate_llm_response(self, prompt: str, api_key: str, provider: str) -> str:
        if not api_key:
            return "Auto-commit: Updates applied."
        try:
            if provider == "groq":
                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                data = {
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                }
                async with httpx.AsyncClient(timeout=15.0) as client:
                    res = await client.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=data)
                    res.raise_for_status()
                    return res.json()["choices"][0]["message"]["content"].strip()
            elif provider == "gemini":
                from google import genai
                client = genai.Client(api_key=api_key)
                for m in ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash"]:
                    try:
                        response = await asyncio.wait_for(
                            asyncio.to_thread(client.models.generate_content, model=m, contents=prompt),
                            timeout=10.0,
                        )
                        if response and response.text:
                            return response.text.strip()
                    except Exception:
                        continue
                return "Auto-commit: Updates applied."
            return "Auto-commit: Updates applied."
        except Exception:
            return "Auto-commit: Updates applied."

    def _result(self, success: bool, stdout: str, stderr: str, cmd: str) -> Dict[str, Any]:
        return {
            "success": success,
            "stdout": stdout,
            "stderr": stderr,
            "action": "GIT_AUTOMATION",
            "sysCommand": cmd
        }

    async def verify(self, execution_result: Dict[str, Any]) -> bool:
        return execution_result.get("success", False)
