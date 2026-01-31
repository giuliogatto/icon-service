FROM python:3.11-slim

# Install git for cloning the icon repository
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY scripts/ ./scripts/

# Make startup script executable
RUN chmod +x /app/scripts/startup.sh

# Expose the API port
EXPOSE 9060

# Set environment variables
ENV ICONS_DIR=/icons
ENV DB_PATH=/db/icons.db
ENV PYTHONUNBUFFERED=1

# Run startup script
ENTRYPOINT ["/app/scripts/startup.sh"]
