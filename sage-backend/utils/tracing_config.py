import re

import langsmith
from langsmith.anonymizer import create_anonymizer

_IMAGE_DATA_URL = re.compile(r"data:image/[^,\s]+,[A-Za-z0-9+/=]+")
_PDF_BASE64 = re.compile(r"JVBERi0xL[a-zA-Z0-9+/]+={0,2}")


def setup_tracing() -> None:
    anonymizer = create_anonymizer(
        [
            {"pattern": _IMAGE_DATA_URL, "replace": "[image redacted]"},
            {"pattern": _PDF_BASE64, "replace": "[pdf redacted]"},
        ],
    )

    langsmith.configure(client=langsmith.Client(anonymizer=anonymizer))
