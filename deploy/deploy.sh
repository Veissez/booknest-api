#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec 9>deploy/.deploy.lock
flock -n 9 || { echo "Another deployment is running"; exit 1; }
tag=${1:?Usage: sh deploy/deploy.sh sha-FULL_SHA}
printf "%s\n" "$tag" | grep -Eq "^sha-[0-9a-f]{40}$" || { echo "Invalid image tag"; exit 1; }
test -f deploy/.env || { echo "Missing deploy/.env"; exit 1; }
test "$(grep -c "^APP_TAG=" deploy/.env)" -eq 1 || { echo "Expected exactly one APP_TAG entry"; exit 1; }
set -a
. ./deploy/.env
set +a
previous=${APP_TAG:-}
APP_TAG=$tag
export APP_TAG
case "${PUBLIC_URL:-}" in https://*) ;; *) echo "PUBLIC_URL must use HTTPS"; exit 1 ;; esac
dc() { docker compose --env-file deploy/.env -f deploy/compose.yaml "$@"; }
dc config --quiet
previous_container=$(dc ps -a -q booknest-app)
if [ -n "$previous_container" ]; then
    test -n "$previous" || { echo "Previous image tag is missing"; exit 1; }
    python3 deploy/check_deployment.py "$previous_container" "$APP_IMAGE:$previous" "$PUBLIC_URL"
fi
dc pull booknest-app
if dc up -d --wait --wait-timeout 180 booknest-app; then
    code=$(curl -sS -o /dev/null -w "%{http_code}" --connect-timeout 5 --max-time 15 "${PUBLIC_URL%/}/health") || code=000
else
    code=000
fi
if [ "$code" != 200 ] || ! python3 deploy/check_deployment.py "$(dc ps -q booknest-app)" "$APP_IMAGE:$tag" "$PUBLIC_URL"; then
    echo "Deployment failed: health HTTP=$code"
    if [ -n "$previous" ] && [ "$previous" != "$tag" ]; then
        export APP_TAG="$previous"
        if dc up -d --wait --wait-timeout 180 booknest-app && python3 deploy/check_deployment.py "$(dc ps -q booknest-app)" "$APP_IMAGE:$previous" "$PUBLIC_URL"; then
            echo "Previous deployment verified"
        else
            echo "Rollback failed: inspect containers"
        fi
    fi
    exit 1
fi
umask 077
sed "s/^APP_TAG=.*/APP_TAG=$tag/" deploy/.env > deploy/.env.next
mv deploy/.env.next deploy/.env
printf "Current: %s, health through proxy: %s\n" "$tag" "$code"
