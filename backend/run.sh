#!/bin/bash

# Script to run the Flask backend
# Make sure PostgreSQL is running first: docker-compose up -d

echo "Starting Flask backend..."
echo "Make sure PostgreSQL is running: docker-compose up -d"
echo ""

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run Flask app
python app.py

