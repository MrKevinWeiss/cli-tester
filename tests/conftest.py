# Register the clitag pytest plugin during development (without an installed package).
# When clitag is installed, the pytest11 entry-point handles this automatically.
import importlib.metadata

try:
    importlib.metadata.distribution("clitag")
except importlib.metadata.PackageNotFoundError:
    pytest_plugins = ["clitag.pytest_plugin"]
