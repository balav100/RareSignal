# Deployment

## Target

Use a public Hugging Face Docker Space on CPU Basic. Official hardware documentation lists 2 vCPUs and 16 GB RAM at no charge. On free hardware Spaces sleep after inactivity and may have a cold start. Local storage is ephemeral, and the application processes uploads in memory. [Spaces overview](https://huggingface.co/docs/hub/spaces-overview) · [Docker Spaces](https://huggingface.co/docs/hub/spaces-sdks-docker)

Render Free offers 0.1 CPU and 512 MB RAM, sleeps after 15 minutes of inactivity and shares 750 free instance hours per workspace per month. The shared hours make it unsuitable for keeping ten separate services available. [Render Free](https://render.com/docs/free)

## Account setup

1. Sign into Hugging Face and create a **public** Space named `RareSignal` with **Docker**, **Blank** and **CPU Basic**. Use a dedicated Space for this repository. Copy its public application URL from the Space settings.
2. In GitHub, open the repository **Settings → Environments** and create `production`. Add reviewers if the repository's plan supports that control.
3. Under **Settings → Secrets and variables → Actions**, set repository variables `HF_SPACE` to `owner/RareSignal` and `LIVE_URL` to the public HTTPS application origin. In the `production` environment, add `HF_TOKEN` as a secret using a Hugging Face fine-grained token with write access to that Space. Never put the token in source or workflow inputs.
4. Push an approved change to `main` after setting variables. On CI success, CD uploads that revision and checks the resulting Space commit and running status before running the HTTPS sample smoke test.
5. In Chromium, open the public URL and verify detector switching, threshold selection, sample scoring, upload and export. Run `python tools/browser_smoke.py PUBLIC_URL` without the test environment's HTTPS override. Inspect the Space logs for startup and inference errors.

Status: no authenticated Hugging Face integration or configured deployment secret was available in the execution environment. Public deployment and remote smoke testing are pending.
