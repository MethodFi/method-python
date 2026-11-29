import os
import pytest


_OFFLINE_RESOURCE_TEST_FILES = {
    'WebhookVerification_test.py',
}


def pytest_collection_modifyitems(config, items):
    api_key = os.getenv('API_KEY')
    skip_live = pytest.mark.skip(reason='API_KEY is not set; skipping live dev API integration tests.')

    for item in items:
        path = str(item.fspath).replace('\\', '/')
        filename = os.path.basename(path)
        if '/test/resources/' in path and filename not in _OFFLINE_RESOURCE_TEST_FILES:
            item.add_marker(pytest.mark.integration)
            if not api_key:
                item.add_marker(skip_live)
