set -e

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$SCRIPT_DIR/../.." && pwd)"

cd "$PROJECT_ROOT/backend/auction_system"

echo "Backend build"

docker compose build 

docker compose run --rm backend python manage.py test

cd "$PROJECT_ROOT/frontend"

echo "Frontend build"

npm ci

npm run lint

npm run build

cd "$PROJECT_ROOT/backend/auction_system"

docker compose up -d