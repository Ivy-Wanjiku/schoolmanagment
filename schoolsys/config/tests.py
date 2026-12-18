import importlib
import os
from unittest import TestCase
from unittest.mock import patch

from django.http.request import validate_host


class VercelAllowedHostsTests(TestCase):
    def test_vercel_service_hosts_are_allowed_without_wildcards(self):
        import config.settings as project_settings

        original_environment = os.environ.copy()
        environment = original_environment.copy()
        environment.update({
            "VERCEL": "1",
            "DEBUG": "1",
            "ALLOWED_HOSTS": " .custom.test, .other.test ",
        })
        try:
            with patch.dict(os.environ, environment, clear=True):
                configured = importlib.reload(project_settings)
                allowed_hosts = configured.ALLOWED_HOSTS
                self.assertIn(".vercel.app", allowed_hosts)
                self.assertIn(".services.vercel-infra.com", allowed_hosts)
                self.assertIn(".custom.test", allowed_hosts)
                self.assertNotIn("*", allowed_hosts)
                self.assertTrue(validate_host("api.abc123.services.vercel-infra.com", allowed_hosts))
                self.assertTrue(validate_host("x.vercel.app", allowed_hosts))
                self.assertFalse(validate_host("evil.com", allowed_hosts))
        finally:
            with patch.dict(os.environ, original_environment, clear=True):
                importlib.reload(project_settings)
