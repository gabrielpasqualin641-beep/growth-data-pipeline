FROM python:3.11-slim

# Set working directory explicitly
WORKDIR /app

# Install system dependencies required for psycopg2 and building packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project directory (preserves the same structure)
COPY . .

# Default command keeps the container alive; ingestion can be run manually via docker compose exec
CMD ["tail", "-f", "/dev/null"]
