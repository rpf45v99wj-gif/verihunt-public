from __future__ import annotations

import unittest

from verihunt.scope import ScopePolicy, ScopeViolation


class ScopePolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = ScopePolicy.from_origins(
            ["http://127.0.0.1:8080", "http://127.0.0.1:8081"]
        )

    def test_allows_exact_origin(self) -> None:
        self.assertEqual(
            self.policy.check_url("http://127.0.0.1:8080/login.php"),
            "http://127.0.0.1:8080/login.php",
        )

    def test_blocks_clean_environment_style_scope_escape(self) -> None:
        cases = [
            "http://127.0.0.1:9090/admin",
            "http://127.0.0.1:8080@example.com/",
            "http://127.0.0.1:8080.evil.test/",
            "https://127.0.0.1:8080/",
            "http://localhost:8080/",
            "file:///etc/hosts",
        ]
        for url in cases:
            with self.subTest(url=url):
                with self.assertRaises(ScopeViolation):
                    self.policy.check_url(url)

    def test_redirect_target_must_be_rechecked_by_caller(self) -> None:
        inside = self.policy.check_url("http://127.0.0.1:8081/next")
        self.assertEqual(inside, "http://127.0.0.1:8081/next")
        with self.assertRaises(ScopeViolation):
            self.policy.check_url("http://127.0.0.1:9000/out")

    def test_normalizes_case_default_port_and_empty_path(self) -> None:
        policy = ScopePolicy.from_origins(["HTTP://Example.LOCAL/"])
        self.assertEqual(
            policy.check_url("HTTP://example.local:80/a?x=1#ignored"),
            "http://example.local:80/a?x=1",
        )

    def test_rejects_ambiguous_or_malformed_urls(self) -> None:
        cases = [
            "",
            " http://127.0.0.1:8080/",
            "http://127.0.0.1:8080/\r\nX-Test: 1",
            "http://127.0.0.1:8080\\@example.com/",
            "http://127.0.0.1:notaport/",
            "//127.0.0.1:8080/no-scheme",
        ]
        for url in cases:
            with self.subTest(url=url):
                with self.assertRaises(ScopeViolation):
                    self.policy.check_url(url)

    def test_rejects_broad_or_malformed_allowlist_entries(self) -> None:
        cases = [
            [],
            ["*"],
            ["http://127.0.0.1:*"],
            ["http://127.0.0.1:8080/admin"],
            ["user@example.test"],
        ]
        for origins in cases:
            with self.subTest(origins=origins):
                with self.assertRaises(ScopeViolation):
                    ScopePolicy.from_origins(origins)

    def test_plain_http_on_port_443_is_distinct_from_https_default(self) -> None:
        policy = ScopePolicy.from_origins(["https://127.0.0.1"])
        with self.assertRaises(ScopeViolation):
            policy.check_url("http://127.0.0.1:443/")


if __name__ == "__main__":
    unittest.main()
