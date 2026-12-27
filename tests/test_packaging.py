"""Guard the PEP 561 typing marker shipped with the package."""

import unittest
from importlib.resources import files


class PackagingTests(unittest.TestCase):
    def test_py_typed_marker_is_shipped(self) -> None:
        # Without py.typed, Pylance/pyright and mypy report the package
        # as untyped ("missing type stubs") despite the inline annotations.
        self.assertTrue((files("simple_openai") / "py.typed").is_file())

    def test_models_reexported_from_package(self) -> None:
        from simple_openai.models import OpenAITool
        from simple_openai.models.open_ai_models import OpenAITool as Direct

        self.assertIs(OpenAITool, Direct)
