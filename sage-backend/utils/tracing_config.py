import re

import langsmith
from langsmith.anonymizer import create_anonymizer

_IMAGE_DATA_URL = re.compile(r"data:image/[^,\s]+,[A-Za-z0-9+/=]+")


def setup_tracing() -> None:
    image_anonymizer = create_anonymizer(
        [{"pattern": _IMAGE_DATA_URL, "replace": "[image redacted]"}],
    )
    langsmith.configure(
        client=langsmith.Client(
            hide_inputs=image_anonymizer,
            hide_outputs=image_anonymizer,
        ),
    )
