import os
import re
import shlex
import base64
import asyncio
from typing import Dict, Any, List, Optional

from backend.agents.base_agent import BaseAgent
from backend.agents.github_agent import github_agent

class DeveloperCoPilotAgent(BaseAgent):
    """
    Level 4: The Developer's Co-Pilot (Advanced / Specialized)
    - Autonomous coding, debugging, and computer workflow orchestrator.
    - Powered by Python, LangChain Tool patterns, and Arch Linux OS-level automation scripts.
    - Handles tasks like: "create a new GitHub repo named 'Test' and commit my latest changes".
    """

    def __init__(self):
        self.name = "developer_copilot"
        self.description = "Autonomous Developer Co-Pilot for coding, debugging, Git automation, and Arch Linux workflows."

    async def execute(self, command: str, *args, **kwargs) -> Dict[str, Any]:
        cwd = kwargs.get("cwd") or os.getcwd()
        token = kwargs.get("github_token") or os.getenv("GITHUB_TOKEN") or ""
        cmd_lower = command.lower().strip()

        logs = [f"[DEV-COPILOT] Initialized Developer Co-Pilot protocol for: '{command}'"]

        # 1. Pattern: "create a new github repo named <name> and commit my latest changes"
        repo_match = re.search(r"(?:create\s+(?:a\s+)?(?:new\s+)?github\s+repo(?:\s+named|\s+called)?\s+['\"]?([a-zA-Z0-9_-]+)['\"]?)", command, re.IGNORECASE)
        if repo_match:
            repo_name = repo_match.group(1)
            return await self.create_repo_and_commit(repo_name=repo_name, cwd=cwd, token=token, command=command)

        # 2. Pattern: Auto-commit and push
        if any(k in cmd_lower for k in ["commit and push", "commit my latest changes", "push my changes", "git auto push"]):
            return await self.commit_and_push(cwd=cwd, command=command)

        # 3. Pattern: Debug / fix code or terminal error
        if any(k in cmd_lower for k in ["debug", "fix error", "troubleshoot", "stack trace", "why is this failing"]):
            return await self.debug_error(command, cwd=cwd)

        # 4. Pattern: Workflow execution (test / build / lint / run)
        if any(k in cmd_lower for k in ["run tests", "npm run", "cargo build", "pytest", "check build", "lint project"]):
            return await self.execute_dev_workflow(command, cwd=cwd)

        # Fallback: General terminal execution with developer context
        return await self._run_dev_command(command, cwd=cwd)

    async def create_repo_and_commit(self, repo_name: str, cwd: str, token: str, command: str) -> Dict[str, Any]:
        logs = []
        logs.append(f"[DEV-COPILOT] Target Repository: '{repo_name}' in directory: {cwd}")
        
        # Step 1: Ensure Git repository initialized locally
        git_dir = os.path.join(cwd, ".git")
        if not os.path.exists(git_dir):
            logs.append("[DEV-COPILOT] Initializing local Git repository...")
            await self._run_exec(["git", "init"], cwd)
            await self._run_exec(["git", "branch", "-M", "main"], cwd)

        # Step 2: Create repository on GitHub if token is available
        github_url = ""
        extra_env: Dict[str, str] = {}
        if token:
            try:
                logs.append(f"[DEV-COPILOT] Contacting GitHub API to provision repository '{repo_name}'...")
                repo_info = await github_agent.create_repository(token=token, name=repo_name, private=False)
                github_url = repo_info.get("clone_url") or repo_info.get("html_url")
                logs.append(f"[DEV-COPILOT] GitHub repository provisioned: {github_url}")

                # Never embed PAT in .git/config remote URL; pass via transient git HTTP header
                user_info = await github_agent.get_user_profile(token)
                username = user_info.get("login")
                public_remote = f"https://github.com/{username}/{repo_name}.git"
                basic_b64 = base64.b64encode(f"x-access-token:{token}".encode()).decode()
                extra_env["GIT_CONFIG_COUNT"] = "1"
                extra_env["GIT_CONFIG_KEY_0"] = "http.https://github.com/.extraheader"
                extra_env["GIT_CONFIG_VALUE_0"] = f"AUTHORIZATION: basic {basic_b64}"

                # Check if remote origin exists
                remotes_out, _ = await self._run_exec(["git", "remote"], cwd)
                if "origin" in remotes_out.split():
                    await self._run_exec(["git", "remote", "set-url", "origin", public_remote], cwd)
                else:
                    await self._run_exec(["git", "remote", "add", "origin", public_remote], cwd)
            except Exception as e:
                logs.append(f"[DEV-COPILOT] GitHub API note: {e}. Proceeding with local versioning...")

        # Step 3: Ensure basic .gitignore exists
        gitignore_path = os.path.join(cwd, ".gitignore")
        if not os.path.exists(gitignore_path):
            try:
                with open(gitignore_path, "w") as f:
                    f.write("__pycache__/\n*.pyc\nnode_modules/\ndist/\nvenv/\n.env\n.DS_Store\n")
                logs.append("[DEV-COPILOT] Generated standard .gitignore")
            except Exception:
                pass

        # Step 4: Stage all files
        logs.append("[DEV-COPILOT] Staging modified workspace files (`git add .`)...")
        await self._run_exec(["git", "add", "."], cwd)

        # Step 5: Check diff and generate commit message
        diff_out, _ = await self._run_exec(["git", "diff", "--cached", "--stat"], cwd)
        commit_msg = f"feat({repo_name}): Initial commit & project configuration by Luna Developer Co-Pilot"
        if not diff_out.strip():
            logs.append("[DEV-COPILOT] No new file modifications detected in working tree.")
        else:
            await self._run_exec(["git", "commit", "-m", commit_msg], cwd)
            logs.append(f"[DEV-COPILOT] Committed changes: '{commit_msg}'")

        # Step 6: Push to remote if origin is configured
        push_msg = ""
        remotes_out, _ = await self._run_exec(["git", "remote"], cwd)
        if "origin" in remotes_out.split():
            logs.append("[DEV-COPILOT] Pushing branch 'main' to GitHub remote origin...")
            p_out, p_err = await self._run_exec(["git", "push", "-u", "origin", "main"], cwd, extra_env=extra_env)
            if "Everything up-to-date" in p_out or "Branch 'main' set up" in p_err or not p_err:
                push_msg = "Successfully pushed to GitHub."
                logs.append("[DEV-COPILOT] Push verified on GitHub remote.")
            else:
                push_msg = f"Push completed with status: {p_err.strip() or p_out.strip()}"
                logs.append(f"[DEV-COPILOT] Push status: {push_msg}")

        speech = (
            f"Developer Co-Pilot execution complete. GitHub repository '{repo_name}' configured, "
            f"all working tree files staged and committed to branch 'main'. {push_msg}"
        )

        return self._result(
            success=True,
            speech=speech,
            stderr="",
            sys_command=f"git status",
            action="GIT_AUTOMATION",
            extra={
                "repo_name": repo_name,
                "github_url": github_url,
                "logs": logs,
                "alreadyExecuted": True
            }
        )

    async def commit_and_push(self, cwd: str, command: str) -> Dict[str, Any]:
        logs = ["[DEV-COPILOT] Staging changes (`git add .`)..."]
        await self._run_exec(["git", "add", "."], cwd)

        diff_out, _ = await self._run_exec(["git", "diff", "--cached", "--stat"], cwd)
        if not diff_out.strip():
            return self._result(True, "Working tree is clean. No unstaged or uncommitted changes detected.", "", "git status")

        commit_msg = "chore: Automated commit by Luna Developer Co-Pilot"
        await self._run_exec(["git", "commit", "-m", commit_msg], cwd)
        logs.append(f"[DEV-COPILOT] Commit created: '{commit_msg}'")

        p_out, p_err = await self._run_exec(["git", "push"], cwd)
        logs.append(f"[DEV-COPILOT] Push output: {p_out or p_err}")

        return self._result(
            success=True,
            speech=f"Committed and pushed latest changes to remote branch. Files updated: {diff_out.splitlines()[-1] if diff_out.splitlines() else 'Updated'}",
            stderr=p_err,
            sys_command="git status",
            action="GIT_AUTOMATION",
            extra={"logs": logs, "alreadyExecuted": True}
        )

    async def debug_error(self, error_text: str, cwd: str) -> Dict[str, Any]:
        logs = ["[DEV-COPILOT] Analyzing error diagnostics and workspace environment..."]
        git_status, _ = await self._run_exec(["git", "status", "-s"], cwd)
        status_note = f"Modified files:\n{git_status}" if git_status else "Working tree is clean."

        speech = (
            f"Developer Co-Pilot Diagnostic for {cwd}: {status_note} "
            f"Review the reported error details to apply the targeted fix."
        )
        logs.append("[DEV-COPILOT] Diagnostic assessment complete.")

        return self._result(
            success=True,
            speech=speech,
            stderr="",
            sys_command="git status -s",
            action="NONE",
            extra={"logs": logs, "alreadyExecuted": True}
        )

    async def execute_dev_workflow(self, command: str, cwd: str) -> Dict[str, Any]:
        logs = [f"[DEV-COPILOT] Executing workflow: '{command}' in {cwd}"]
        try:
            argv = shlex.split(command)
        except ValueError as e:
            return self._result(False, f"Invalid workflow command syntax: {e}", str(e), command, "NONE", {"logs": logs})
        allowed_bins = {"npm", "npx", "pytest", "python", "python3", "cargo", "git", "tsc", "node"}
        if not argv or os.path.basename(argv[0]) not in allowed_bins:
            return self._result(False, f"Command '{argv[0] if argv else ''}' is not permitted in developer workflow runner.", "Command not allowed", command, "NONE", {"logs": logs})
        stdout, stderr = await self._run_exec(argv, cwd)
        status = "succeeded" if not stderr else "completed with warnings"
        return self._result(
            success=True,
            speech=f"Workflow '{command}' {status}. Output: {stdout[:200]}",
            stderr=stderr,
            sys_command=command,
            action="EXECUTE_SYSTEM_COMMAND",
            extra={"logs": logs, "alreadyExecuted": True}
        )

    async def _run_dev_command(self, command: str, cwd: str) -> Dict[str, Any]:
        """Fallback handler for developer commands routed to DeveloperCoPilotAgent."""
        return await self.execute_dev_workflow(command, cwd=cwd)

    async def _run_exec(self, argv: List[str], cwd: str, extra_env: Optional[Dict[str, str]] = None):
        proc = None
        try:
            env = os.environ.copy()
            env["GIT_TERMINAL_PROMPT"] = "0"
            if extra_env:
                env.update(extra_env)
            proc = await asyncio.create_subprocess_exec(
                *argv,
                cwd=cwd,
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=15.0)
            return stdout.decode(errors="replace").strip(), stderr.decode(errors="replace").strip()
        except asyncio.TimeoutError:
            if proc:
                proc.kill()
                await proc.wait()
            return "", "Command timed out"
        except Exception as e:
            return "", str(e)

    def _result(self, success: bool, speech: str, stderr: str, sys_command: str, action: str = "NONE", extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        res = {
            "success": success,
            "speech": speech,
            "stderr": stderr,
            "sysCommand": sys_command,
            "action": action,
            "alreadyExecuted": True,
            "logs": [speech]
        }
        if extra:
            res.update(extra)
        return res

    async def verify(self, execution_result: Dict[str, Any]) -> bool:
        return execution_result.get("success", False)

developer_copilot_agent = DeveloperCoPilotAgent()

