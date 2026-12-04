from pathlib import Path
from typing import BinaryIO
from uuid import UUID, uuid4

from app.core.errors import APIError
from app.rag.service import PDF_LIMIT


class PrivateStorage:
    def __init__(self, root: Path):
        self.root = root

    def path(self, key: UUID) -> Path:
        return self.root / f"{key.hex}.pdf"

    def write(self, source: BinaryIO) -> tuple[UUID, int]:
        prefix = source.read(8)
        if not prefix.startswith(b"%PDF-"):
            raise APIError(422, "invalid_input", "Expected a PDF file.")
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        key = uuid4()
        size = len(prefix)
        path = self.path(key)
        try:
            with path.open("xb") as output:
                path.chmod(0o600)
                output.write(prefix)
                while data := source.read(65536):
                    size += len(data)
                    if size > PDF_LIMIT:
                        raise APIError(413, "invalid_input", "PDF exceeds the upload size limit.")
                    output.write(data)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return key, size

    def open(self, key: UUID) -> BinaryIO:
        try:
            return self.path(key).open("rb")
        except FileNotFoundError:
            raise APIError(404, "not_found", "Resource file is unavailable.") from None

    def remove(self, key: UUID) -> None:
        self.path(key).unlink(missing_ok=True)
