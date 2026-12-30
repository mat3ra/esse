"""
Reads a helpdoc definition file of a Quantum ESPRESSO release, from a local path or from the
upstream repository at a release tag. Downloads are cached, since releases do not change.
The files are not committed to ESSE: Quantum ESPRESSO is GPL-2.0 licensed, ESSE is Apache-2.0.
"""

import os
import urllib.request

UPSTREAM_RAW_URL = "https://raw.githubusercontent.com/QEF/q-e/{tag}/{path}"


def read_definition_text(tag: str, path_in_repository: str, cache_directory: str) -> str:
    cache_path = os.path.join(cache_directory, tag, path_in_repository)
    if not os.path.exists(cache_path):
        download(UPSTREAM_RAW_URL.format(tag=tag, path=path_in_repository), cache_path)
    with open(cache_path, encoding="utf-8") as definition_file:
        return definition_file.read()


def download(url: str, destination: str) -> None:
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    with urllib.request.urlopen(url, timeout=60) as response:
        content = response.read()
    with open(destination, "wb") as destination_file:
        destination_file.write(content)
