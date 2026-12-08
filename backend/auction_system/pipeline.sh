set -e

PROJECT_ROOT="/mnt/c/Users/CYCUC/Documents/MLik/REST_Project"

cd "$PROJECT_ROOT/backend/auction_system"

echo "Backend build"

docker compose build backend

docker compose run --rm backend python manage.py test

cd "$PROJECT_ROOT/frontend"

echo "Frontend build"

npm ci

npm run lint

npm run build

cd "$PROJECT_ROOT/backend/auction_system"

docker compose up -d