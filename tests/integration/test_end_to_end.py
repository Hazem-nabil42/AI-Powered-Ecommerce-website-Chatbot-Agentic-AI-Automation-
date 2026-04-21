import json
from pathlib import Path

from django.core.management import call_command


def test_end_to_end_pipeline_creates_output(tmp_path, settings) -> None:
    settings.OUTPUT_DIR = str(tmp_path)
    call_command("scrape_to_json", category="electronics")

    output_files = list(Path(tmp_path).glob("products_electronics_*.json"))
    assert output_files, "Expected output product file"

    with output_files[0].open("r", encoding="utf-8") as handle:
        payloads = json.load(handle)
    assert isinstance(payloads, list)
    assert payloads
    assert payloads[0]["platform"] == "amazon"
