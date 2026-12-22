"""P7-S2 P02 (CHG-0415): opt-in isolated qualification store project."""
import pytest

import manual_processing
from manual_import import ManualImportError


def test_default_store_project_is_the_owner_ui_store():
    assert manual_processing.store_project({}) == "maintidoc-ui-local"


def test_qualification_store_project_is_selectable():
    env = {manual_processing.STORE_PROJECT_VARIABLE: "maintidoc-p7s2-qual"}
    assert manual_processing.store_project(env) == "maintidoc-p7s2-qual"


@pytest.mark.parametrize("value", ["", "other-project", "maintidoc-UI", "maintidoc-a b", "maintidoc-x;rm"])
def test_invalid_store_project_is_refused(value):
    with pytest.raises(ManualImportError, match="INVALID_CONFIG"):
        manual_processing.store_project({manual_processing.STORE_PROJECT_VARIABLE: value})
