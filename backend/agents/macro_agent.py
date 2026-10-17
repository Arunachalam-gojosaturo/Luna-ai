"""
Macro Agent for Luna OS - Tony Stark Presentation Orchestration & Desktop Control
Integrates scripts/luna_macro.py into Luna's asynchronous core brain and API.
"""

import asyncio
from typing import Optional, Dict, Any
from scripts.luna_macro import route_macro_command

class MacroAgent:
    """Agent responsible for executing Hyprland desktop macros and Tony Stark presentation protocols."""
    
    def __init__(self):
        self.name = "MacroAgent"

    async def execute_if_macro(self, command: str) -> Optional[Dict[str, Any]]:
        """
        Asynchronously checks if command is a macro directive.
        If yes, runs it in an async thread pool and returns the structured result.
        If no, returns None.
        """
        cmd_strip = command.strip()
        # Direct fast check
        is_macro_trigger = any(
            cmd_strip.lower().startswith(prefix)
            for prefix in [
                "/run", "run project", "/stop", "stop project",
                "/link", "open link", "/laptop", "laptop", "/charge", "charge",
                "/battery", "battery", "/status", "/off", "off",
                "/shutdown", "shutdown", "/screenshot", "screenshot",
                "/workspace", "workspace", "/lock", "/help"
            ]
        )
        if not is_macro_trigger:
            return None

        # Execute in async thread so we don't block the FastAPI event loop during keystrokes
        result = await asyncio.to_thread(route_macro_command, cmd_strip)
        return result

macro_agent = MacroAgent()
