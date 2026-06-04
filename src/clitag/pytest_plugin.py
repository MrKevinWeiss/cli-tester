"""pytest plugin for clitag — provides the ``cli_tester`` fixture."""

import pytest

from clitag import CliTester


@pytest.fixture()
def cli_tester() -> CliTester:
    """Return a fresh ``CliTester`` with no coverage prefix configured.

    Override in your ``conftest.py`` to inject a project-specific subclass.

    Example:
        ::

            class MyTester(CliTester):
                CLI_PREFIX = "my_tool_"
                CLI_PREFIX_REPLACE = "my_tool.cli_"


            @pytest.fixture()
            def cli_tester() -> MyTester:
                return MyTester()
    """
    return CliTester()
