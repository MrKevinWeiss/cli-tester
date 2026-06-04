"""A CLI tester and documentation generator."""

from __future__ import annotations

import os
import sys
import time

if sys.platform == "win32":
    from pexpect.popen_spawn import PopenSpawn
else:
    import pexpect


class CliTester:
    """Run CLI subprocesses, collect output, and generate Markdown documentation.

    Commands are executed via ``run_step``; results are rendered with
    ``format_md``.  Set ``CLI_PREFIX`` / ``CLI_PREFIX_REPLACE`` to enable
    transparent ``coverage run -m`` wrapping for subprocess coverage tracking.

    Example:
        Subclass convention (recommended)::

            class MyTester(CliTester):
                CLI_PREFIX = "my_tool_"
                CLI_PREFIX_REPLACE = "my_tool.cli_"

        Or pass at construction for one-off use::

            ct = CliTester(cli_prefix="my_tool_", cli_prefix_replace="my_tool.cli_")
    """

    CLI_PREFIX: str | None = None
    CLI_PREFIX_REPLACE: str | None = None
    DEFAULT_START_WAIT_TIME: float = 0.2
    DEFAULT_PROCESS_TIMEOUT: int = 2

    def __init__(
        self,
        cli_prefix: str | None = None,
        cli_prefix_replace: str | None = None,
        cwd: str | None = None,
        cov_rc: str | None = None,
        cov_data_file: str | None = None,
    ) -> None:
        """Initialize the CLI tester.

        Args:
            cli_prefix: Overrides ``CLI_PREFIX`` for this instance.
            cli_prefix_replace: Overrides ``CLI_PREFIX_REPLACE`` for this instance.
            cwd: Working directory for spawned processes. Defaults to ``os.getcwd()``.
            cov_rc: Path to the ``.coveragerc`` file. Defaults to ``<cwd>/.coveragerc``.
            cov_data_file: Path to the coverage data file. Defaults to
                ``<cwd>/.coverage``.
        """
        self.title: str | None = None
        self.description: str | None = None
        self.footer: str | None = None

        self.cwd = cwd or os.getcwd()

        if cli_prefix is not None:
            self.CLI_PREFIX = cli_prefix
        if cli_prefix_replace is not None:
            self.CLI_PREFIX_REPLACE = cli_prefix_replace

        self.cov_rc = cov_rc or os.path.join(self.cwd, ".coveragerc")
        self.cov_data_file = cov_data_file or os.path.join(self.cwd, ".coverage")

        if self.CLI_PREFIX is not None:
            os.environ["COVERAGE_PROCESS_START"] = self.cov_rc

        self._step_results: list[tuple[str | None, str, str]] = []
        self._async_procs: list = []

    def _cmd_to_coverage(self, cmd: str) -> str:
        """Rewrite cmd to ``coverage run -m`` form if it matches ``CLI_PREFIX``."""
        if self.CLI_PREFIX is None or self.CLI_PREFIX_REPLACE is None:
            return cmd
        if self.CLI_PREFIX.replace("-", "_") not in cmd.replace("-", "_"):
            return cmd
        cmd = cmd.replace("-", "_")
        cmd = cmd.replace(self.CLI_PREFIX, self.CLI_PREFIX_REPLACE)
        full_cmd = "coverage run "
        full_cmd += f"--data-file={self.cov_data_file} "
        full_cmd += f"--rcfile={self.cov_rc} -m {cmd}"
        return full_cmd

    def _build_cmd_list(self, cmd: str, args: list[str]) -> list[str]:
        """Build the argv list for subprocess execution.

        Applies ``coverage run -m`` wrapping when ``CLI_PREFIX`` matches.
        Using a list avoids shell-quoting issues with paths that contain spaces.
        """
        if self.CLI_PREFIX is None or self.CLI_PREFIX_REPLACE is None:
            return [cmd] + args
        normalized = cmd.replace("-", "_")
        if self.CLI_PREFIX.replace("-", "_") not in normalized:
            return [cmd] + args
        module = normalized.replace(self.CLI_PREFIX, self.CLI_PREFIX_REPLACE)
        return [
            "coverage",
            "run",
            f"--data-file={self.cov_data_file}",
            f"--rcfile={self.cov_rc}",
            "-m",
            module,
        ] + args

    def run_step(
        self,
        cmd: str,
        args: list[str] | None = None,
        sendlines: list[str] | None = None,
        description: str | None = None,
        timeout: int | None = None,
        skip_read: bool = False,
        cwd: str | None = None,
    ) -> str:
        """Run a command as a subprocess and record the result.

        Args:
            cmd: Command to run, e.g. ``"echo"`` or ``"my-tool-cmd"``.
            args: Extra arguments appended to the command.
            sendlines: Lines sent to the process stdin after launch.
            description: Step label in ``format_md``. ``None`` omits numbering.
            timeout: Seconds before the process times out.
            skip_read: Return immediately without reading output; process is
                kept in ``_async_procs``.
            cwd: Working directory override for this step.

        Returns:
            Decoded stdout, or ``""`` when ``skip_read`` is ``True``.
        """
        cmd_list = self._build_cmd_list(cmd, args or [])
        step_cmd = f"{cmd} {' '.join(args or [])}".rstrip()
        if sys.platform == "win32":
            child = PopenSpawn(
                cmd=cmd_list,
                timeout=timeout or self.DEFAULT_PROCESS_TIMEOUT,
                cwd=cwd or self.cwd,
            )
        else:
            child = pexpect.spawn(
                command=cmd_list[0],
                args=cmd_list[1:],
                timeout=timeout or self.DEFAULT_PROCESS_TIMEOUT,
                cwd=cwd or self.cwd,
            )
        time.sleep(self.DEFAULT_START_WAIT_TIME)
        for line in sendlines or []:
            child.sendline(line)
        if skip_read:
            self._async_procs.append(child)
            self._step_results.append((description, step_cmd, ""))
            return ""
        output = child.read().decode().replace("\r\n", "\n")
        self._step_results.append((description, step_cmd, output))
        return output

    def format_md(self) -> str:
        """Render all recorded steps as a Markdown document.

        Steps with ``description=None`` appear as unlabelled code blocks.

        Returns:
            Markdown string with title, description, numbered steps, and footer.
        """
        out = ""
        if self.title:
            out += f"# {self.title}\n\n"
        if self.description:
            out += f"{self.description}\n\n"
        out += "## Steps\n\n"
        skips = 0
        for idx, (desc, cmd, output) in enumerate(self._step_results):
            if desc is None:
                skips += 1
            else:
                out += f"{idx - skips + 1}. {desc}\n"
            out += f"```bash\n$ {cmd}\n"
            out += f"{output}```\n\n"
        if self.footer:
            out += f"{self.footer}\n"
        return out
