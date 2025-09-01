# modular/tests/test_verification_service_config.py

import os
import tempfile
import importlib

def test_load_dotenv_and_settings(monkeypatch):
    # Create a temp .env file
    env_content = "HOST=1.2.3.4\nPORT=9999\n"
    with tempfile.NamedTemporaryFile("w", delete=False) as f:
        f.write(env_content)
        path = f.name

    monkeypatch.setattr("verification_service.config._load_dotenv", lambda p=path: None)
    monkeypatch.setenv("HOST", "5.6.7.8")
    monkeypatch.setenv("PORT", "1234")

    import verification_service.config as cfg
    importlib.reload(cfg)
    assert cfg.settings.HOST == "5.6.7.8"
    assert cfg.settings.PORT == 1234
