"""Export the executable app's REST contract without starting services."""

from pathlib import Path
from secrets import token_urlsafe

import yaml

from app.core.ai_adapter import ProviderUnavailable
from app.core.config import Settings
from app.main import create_app

if __name__ == "__main__":
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://localhost/classsync",
        jwt_secret=token_urlsafe(),
    )
    app = create_app(settings, provider=ProviderUnavailable(), start_workers=False)
    output = Path(__file__).resolve().parents[1] / "contracts" / "openapi.yaml"
    output.write_text(
        yaml.safe_dump(app.openapi(), allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
