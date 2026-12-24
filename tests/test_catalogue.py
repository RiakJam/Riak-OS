from riak_os.models import AppEntry, AppCategory, CompatibilityStatus
from riak_os.catalogue import AppCatalogue


def test_supported_windows_app_needs_wine_config():
    cat = AppCatalogue([
        AppEntry("WinApp", AppCategory.WINDOWS_DESKTOP, "1.0",
                 CompatibilityStatus.SUPPORTED, "wine-profile",
                 test_task="save file", release_decision="include")
    ])
    assert any("Wine config" in p for p in cat.validate())