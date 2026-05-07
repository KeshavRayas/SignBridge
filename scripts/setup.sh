#!/bin/bash
set -e

echo "Setting up SignBridge development environment..."

echo "Installing frontend dependencies..."
cd apps/web && bun install && cd ../..

echo "Installing backend dependencies..."
cd apps/api && pip install -r requirements.txt && cd ../..

echo "Creating directories..."
mkdir -p ai/inference/piper_models
mkdir -p ai/datasets
mkdir -p apps/api/app/trained_models

echo "Setup complete!"
echo ""
echo "Start backend: cd apps/api && python -m app.main"
echo "Start frontend: cd apps/web && bun run dev"
