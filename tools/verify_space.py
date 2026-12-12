"""Wait for the specific Hugging Face Space revision, then run HTTPS smoke."""
import json
import os
import re
import subprocess
import tempfile
import time
import tarfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from huggingface_hub import HfApi

from smoke import verify


def main():
    space = os.environ["HF_SPACE"]
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", space):
        raise ValueError("HF_SPACE must be owner/name.")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    latest = subprocess.check_output(["git", "ls-remote", "origin", "refs/heads/main"], text=True).split()[0]
    if latest != revision:
        raise RuntimeError(f"Main advanced beyond verified commit {revision}.")
    if not os.environ["LIVE_URL"].startswith("https://"):
        raise ValueError("Set LIVE_URL to the Space's public HTTPS endpoint.")
    api = HfApi(token=os.environ["HF_TOKEN"])
    current = api.repo_info(space, repo_type="space")
    with tempfile.TemporaryDirectory() as staging:
        with tempfile.TemporaryFile() as archive:
            subprocess.run(["git", "archive", revision], stdout=archive, check=True)
            archive.seek(0)
            with tarfile.open(fileobj=archive) as source:
                source.extractall(staging, filter="data")
        deployment = api.upload_folder(
            repo_id=space, repo_type="space", folder_path=staging,
            parent_commit=current.sha, commit_message=f"Deploy RareSignal {revision}",
        )
    revision = deployment.oid
    url = f"https://huggingface.co/api/spaces/{space}"
    for _ in range(60):
        try:
            request = Request(url, headers={"Authorization": f"Bearer {os.environ['HF_TOKEN']}"})
            with urlopen(request, timeout=15) as response:
                status = json.load(response)
            phase = status.get("runtime", {}).get("stage")
            if status.get("sha") == revision and phase == "RUNNING":
                verify(os.environ["LIVE_URL"].rstrip("/"))
                return
            if status.get("sha") == revision and phase in {"BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR"}:
                raise RuntimeError(f"Space reported {phase} for {revision}.")
        except HTTPError as error:
            if error.code not in {429, 502, 503, 504}:
                raise
        except URLError:
            pass
        time.sleep(15)
    raise TimeoutError("The pushed Space revision did not reach RUNNING before the verification deadline.")


if __name__ == "__main__":
    main()
