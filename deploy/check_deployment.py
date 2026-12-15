import json
import subprocess
import sys
import urllib.request
import uuid


def docker(*args: str) -> str:
    return subprocess.check_output(
        ["docker", *args], text=True, stderr=subprocess.STDOUT, timeout=20
    ).strip()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


container, image, url = sys.argv[1:4]
url = url.rstrip("/")
require(
    docker("inspect", "--format", "{{.Config.Image}}", container) == image,
    "Unexpected container image tag",
)
require(
    docker("inspect", "--format", "{{.Image}}", container)
    == docker("image", "inspect", "--format", "{{.Id}}", image),
    "Unexpected container image ID",
)
require(
    docker("inspect", "--format", "{{.State.Health.Status}}", container) == "healthy",
    "Container is not healthy",
)
request_id = "booknest-deploy-" + uuid.uuid4().hex
request = urllib.request.Request(url + "/health", headers={"X-Request-ID": request_id})
with urllib.request.urlopen(request, timeout=15) as response:
    require(response.status == 200, "Public health failed")
    require(response.geturl() == url + "/health", "Unexpected public health redirect")
    require(response.headers.get("X-Request-ID") == request_id, "Request ID mismatch")
    require(
        json.load(response) == {"status": "healthy", "database": "ok"},
        "Database health failed",
    )
with urllib.request.urlopen(url + "/version", timeout=15) as response:
    require(
        json.load(response).get("team") == "BookNest", "Public route is not BookNest"
    )
lines = docker("logs", "--since", "2m", container).splitlines()
records = [json.loads(line) for line in lines if line.startswith("{")]
require(
    any(
        record.get("request_id") == request_id
        and record.get("path") == "/health"
        and record.get("status") == 200
        for record in records
    ),
    "Request not found in expected container logs",
)
print("Verified image, public BookNest health and request log:", request_id)
