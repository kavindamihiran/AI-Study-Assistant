from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings, public_origin
from app.main import create_app


RUNTIME_DIR = Path(__file__).parent / ".runtime-data"


class PublicOriginTests(unittest.TestCase):
    def test_expands_bare_render_service_names(self) -> None:
        self.assertEqual(
            public_origin("studyos-api-64pu"),
            "https://studyos-api-64pu.onrender.com",
        )

    def test_keeps_complete_addresses(self) -> None:
        for value, expected in {
            "https://study.example.com/": "https://study.example.com",
            "http://127.0.0.1:3200": "http://127.0.0.1:3200",
            "study.example.com": "https://study.example.com",
            "localhost": "https://localhost",
            "": "",
        }.items():
            with self.subTest(value=value):
                self.assertEqual(public_origin(value), expected)


class RenderServiceAddressTests(unittest.TestCase):
    def setUp(self) -> None:
        shutil.rmtree(RUNTIME_DIR, ignore_errors=True)
        self.app = create_app(
            Settings(
                data_dir=RUNTIME_DIR,
                frontend_url="studyos-web",
                public_base_url="studyos-api-64pu",
                mcp_signing_secret="test",
            )
        )

    def tearDown(self) -> None:
        self.app.state.database.engine.dispose()
        shutil.rmtree(RUNTIME_DIR, ignore_errors=True)

    def test_accepts_the_public_frontend_and_advertises_the_public_api(self) -> None:
        client = TestClient(self.app)
        preflight = client.options(
            "/api/auth/login",
            headers={
                "Origin": "https://studyos-web.onrender.com",
                "Access-Control-Request-Method": "POST",
            },
        )
        metadata = client.get("/.well-known/oauth-protected-resource").json()

        self.assertEqual(preflight.status_code, 200)
        self.assertEqual(
            metadata["resource"], "https://studyos-api-64pu.onrender.com/mcp"
        )


if __name__ == "__main__":
    unittest.main()
