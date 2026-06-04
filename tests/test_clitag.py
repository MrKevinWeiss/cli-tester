"""Tests for the clitag module."""

import sys

import pytest

import clitag
from clitag import CliTester


def test_import_clitag():
    """Basic import test."""
    assert clitag


# ---------------------------------------------------------------------------
# run_step
# ---------------------------------------------------------------------------


@pytest.mark.skipif(sys.platform == "win32", reason="echo behaviour differs on Windows")
def test_run_step_basic():
    """Running a simple command returns its output."""
    ct = CliTester()
    output = ct.run_step("echo", args=["hello"])
    assert "hello" in output


def test_run_step_basic_cross_platform():
    """Running sys.executable returns its output on all platforms."""
    ct = CliTester()
    output = ct.run_step(sys.executable, args=["-c", "print('hello')"])
    assert "hello" in output


@pytest.mark.skipif(sys.platform == "win32", reason="echo behaviour differs on Windows")
def test_run_step_no_args():
    """run_step works when args is omitted."""
    ct = CliTester()
    output = ct.run_step("echo")
    assert isinstance(output, str)


def test_run_step_no_args_cross_platform():
    """run_step with no args works on all platforms."""
    ct = CliTester()
    output = ct.run_step(sys.executable, args=["-c", ""])
    assert isinstance(output, str)


@pytest.mark.skipif(sys.platform == "win32", reason="echo behaviour differs on Windows")
def test_run_step_records_result():
    """Completed steps are recorded in _step_results."""
    ct = CliTester()
    ct.run_step("echo", args=["world"], description="Say hello")
    assert len(ct._step_results) == 1
    desc, cmd, output = ct._step_results[0]
    assert desc == "Say hello"
    assert "echo" in cmd
    assert "world" in output


def test_run_step_records_result_cross_platform():
    """Completed steps are recorded in _step_results on all platforms."""
    ct = CliTester()
    ct.run_step(sys.executable, args=["-c", "print('world')"], description="Say hello")
    assert len(ct._step_results) == 1
    desc, cmd, output = ct._step_results[0]
    assert desc == "Say hello"
    assert sys.executable in cmd
    assert "world" in output


# ---------------------------------------------------------------------------
# format_md
# ---------------------------------------------------------------------------


@pytest.mark.skipif(sys.platform == "win32", reason="echo behaviour differs on Windows")
def test_format_md_basic():
    """format_md includes title, description, numbered step, and code block."""
    ct = CliTester()
    ct.title = "My Docs"
    ct.description = "An example run."
    ct.footer = "All done."
    ct.run_step("echo", args=["hi"], description="Greet the user")
    md = ct.format_md()
    assert "# My Docs" in md
    assert "An example run." in md
    assert "1. Greet the user" in md
    assert "```bash" in md
    assert "$ echo hi" in md
    assert "All done." in md


def test_format_md_basic_cross_platform():
    """format_md includes expected sections on all platforms."""
    ct = CliTester()
    ct.title = "My Docs"
    ct.description = "An example run."
    ct.footer = "All done."
    ct.run_step(
        sys.executable, args=["-c", "print('hi')"], description="Greet the user"
    )
    md = ct.format_md()
    assert "# My Docs" in md
    assert "An example run." in md
    assert "1. Greet the user" in md
    assert "```bash" in md
    assert sys.executable in md
    assert "All done." in md


@pytest.mark.skipif(sys.platform == "win32", reason="echo behaviour differs on Windows")
def test_format_md_none_description_not_numbered():
    """Steps with description=None appear as code blocks but not as numbered items."""
    ct = CliTester()
    ct.run_step("echo", args=["unlabelled"])  # description=None
    ct.run_step("echo", args=["labelled"], description="Step one")
    md = ct.format_md()
    assert "1. Step one" in md
    # Only one numbered item — the None step must not produce a numbered label
    assert "2." not in md
    assert "```bash" in md


def test_format_md_none_description_not_numbered_cross_platform():
    """Steps with description=None are unlabelled on all platforms."""
    ct = CliTester()
    ct.run_step(sys.executable, args=["-c", "print('unlabelled')"])  # description=None
    ct.run_step(
        sys.executable, args=["-c", "print('labelled')"], description="Step one"
    )
    md = ct.format_md()
    assert "1. Step one" in md
    assert "2." not in md
    assert "```bash" in md


# ---------------------------------------------------------------------------
# coverage prefix convention
# ---------------------------------------------------------------------------


def test_cmd_to_coverage_with_prefix():
    """Commands matching CLI_PREFIX are rewritten to use coverage run -m."""
    ct = CliTester(
        cli_prefix="my_tool_",
        cli_prefix_replace="my_tool.cli_",
    )
    result = ct._cmd_to_coverage("my_tool_cmd")
    assert "coverage run" in result
    assert "-m my_tool.cli_cmd" in result


def test_cmd_to_coverage_no_match():
    """Commands that do not match CLI_PREFIX are returned unchanged."""
    ct = CliTester(
        cli_prefix="my_tool_",
        cli_prefix_replace="my_tool.cli_",
    )
    result = ct._cmd_to_coverage("other_cmd")
    assert result == "other_cmd"


def test_cmd_to_coverage_no_prefix():
    """Without CLI_PREFIX, _cmd_to_coverage is a pass-through."""
    ct = CliTester()
    result = ct._cmd_to_coverage("any_command")
    assert result == "any_command"


def test_coverage_env_not_set_without_prefix():
    """COVERAGE_PROCESS_START should not be forced when no prefix is configured."""
    import os

    env_before = os.environ.get("COVERAGE_PROCESS_START")
    # Remove it so we can assert it is not set by a prefix-less CliTester
    os.environ.pop("COVERAGE_PROCESS_START", None)
    CliTester()
    assert os.environ.get("COVERAGE_PROCESS_START") is None
    # Restore original value if there was one
    if env_before is not None:
        os.environ["COVERAGE_PROCESS_START"] = env_before


def test_subclass_prefix_convention():
    """Subclassing to set CLI_PREFIX is the recommended project-wide pattern."""

    class MyProjectTester(CliTester):
        CLI_PREFIX = "proj_"
        CLI_PREFIX_REPLACE = "proj.cli_"

    ct = MyProjectTester()
    assert ct.CLI_PREFIX == "proj_"
    result = ct._cmd_to_coverage("proj_cmd")
    assert "coverage run" in result
    assert "-m proj.cli_cmd" in result


# ---------------------------------------------------------------------------
# pytest fixture
# ---------------------------------------------------------------------------


def test_pytest_fixture_importable():
    """The cli_tester fixture is importable from clitag.pytest_plugin."""
    from clitag.pytest_plugin import cli_tester

    assert callable(cli_tester)


@pytest.mark.skipif(sys.platform == "win32", reason="echo behaviour differs on Windows")
def test_pytest_fixture_usage(cli_tester):
    """The cli_tester fixture returns a working CliTester instance."""
    output = cli_tester.run_step("echo", args=["fixture"])
    assert "fixture" in output


def test_pytest_fixture_usage_cross_platform(cli_tester):
    """The cli_tester fixture works on all platforms."""
    output = cli_tester.run_step(sys.executable, args=["-c", "print('fixture')"])
    assert "fixture" in output
