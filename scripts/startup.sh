#!/bin/bash
set -e

echo "=== Icon Service Startup ==="

# Run the Python startup/indexing script
python -m app.startup

# Start the FastAPI server
echo "Starting FastAPI server on port 9060..."
exec uvicorn app.main:app --host 0.0.0.0 --port 9060
