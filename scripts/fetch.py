"""Fetch the HCP CKAN packages and archive the exact bytes under their digest."""

import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def read_url(url):
    if urlparse(url).hostname not in {
        "data.gov.ma",
        "www.data.gov.ma",
    } or not url.startswith("https://"):
        raise ValueError(f"Unexpected resource host: {url}")
    with urlopen(url, timeout=45) as response:
        return response.read()


def write_atomic(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        file.write(body)
        temporary = Path(file.name)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    manifest = []
    for code in ("4167", "4166"):
        api = f"https://www.data.gov.ma/data/api/3/action/package_show?id=data_i{code}"
        package = json.loads(read_url(api))["result"]
        ref = ROOT / "data/reference"
        ref.mkdir(parents=True, exist_ok=True)
        (ref / f"ckan-{code}.json").write_text(
            json.dumps(package, ensure_ascii=False, indent=2), encoding="utf8"
        )
        for item in package["resources"]:
            url = item["url"].replace("http://", "https://", 1)
            name = Path(urlparse(url).path).name.lower()
            if Path(name).suffix not in {".csv", ".xlsx"}:
                continue
            body = read_url(url)
            digest = hashlib.sha256(body).hexdigest()
            dest = ROOT / "data/raw" / digest / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if (
                not dest.exists()
                or hashlib.sha256(dest.read_bytes()).hexdigest() != digest
            ):
                write_atomic(dest, body)
            supplied = ROOT / name
            manifest.append(
                dict(
                    dataset=code,
                    filename=name,
                    resource_id=item["id"],
                    url=url,
                    sha256=digest,
                    downloaded_at=datetime.now(timezone.utc).isoformat(),
                    license=package["license_title"],
                    supplied_copy_matches=supplied.exists()
                    and hashlib.sha256(supplied.read_bytes()).hexdigest() == digest,
                )
            )
    write_atomic(
        ref / "resources.json",
        json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf8"),
    )


if __name__ == "__main__":
    main()
