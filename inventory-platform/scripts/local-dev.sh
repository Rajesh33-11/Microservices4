#!/bin/bash
set -e
[ ! -f ".env" ] && cp .env.example .env && echo "Created .env from example"
case "${1:-up}" in
    up)   docker compose up --build -d
          echo "Inventory → http://localhost:8001/docs"
          echo "Orders    → http://localhost:8002/docs"
          echo "Users     → http://localhost:8003/docs" ;;
    down) docker compose down ;;
    logs) docker compose logs -f ${2:-} ;;
    test) for s in inventory-service order-service user-service notification-service; do
              echo "=== $s ===" && cd microservices/$s && python -m pytest tests/ -v && cd ../..
          done ;;
    *) echo "Usage: $0 {up|down|logs|test}" ;;
esac
