# Use uv package manager, ARM64 compatible architecture
FROM --platform=linux/arm64 ghcr.io/astral-sh/uv:python3.11-bookworm-slim

WORKDIR /app

# Install build tools for compiling dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements.txt
COPY requirements.txt .

# Use uv pip to install dependencies
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system --no-cache -r requirements.txt

# Install AWS OpenTelemetry and boto3 (needed for observability + AWS SDK access)
RUN pip install --no-cache-dir "aws-opentelemetry-distro>=0.10.1" boto3

# Copy app source code and pyproject.toml
COPY src/ ./src/
COPY pyproject.toml .

# Running crew.py by file path (see CMD below) only puts its own directory on
# sys.path, not /app/src - so the package's own absolute imports (e.g.
# "from social_media_planner.tools.custom_tool import ...") can't resolve
# without this.
ENV PYTHONPATH=/app/src

# OpenTelemetry Configuration for AgentCore observability
# Change this to a unique name for your agent
ENV OTEL_SERVICE_NAME=social_media_planner_agent
ENV OTEL_TRACES_EXPORTER=otlp
ENV OTEL_METRICS_EXPORTER=otlp

# AWS OpenTelemetry Distribution
ENV OTEL_PYTHON_DISTRO=aws_distro
ENV OTEL_PYTHON_CONFIGURATOR=aws_configurator

# Export Protocol
ENV OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf

# CloudWatch Integration (uncomment and configure as needed)
#ENV OTEL_EXPORTER_OTLP_LOGS_HEADERS = x-aws-log-group=agents/social-media-planner-logs,x-aws-log-stream=default,x-aws-metric-namespace=agents

# Enable Agent Observability
ENV AGENT_OBSERVABILITY_ENABLED=true

# Service Identification
ENV OTEL_TRACES_SAMPLER=always_on
ENV OTEL_RESOURCE_ATTRIBUTES=service.namespace=AgentCore,service.version=1.0

# AWS credentials, SERPER_API_KEY, MODEL, AWS_REGION_NAME etc. are supplied at
# deploy time via the AgentCore Runtime's environment configuration — never
# baked into the image (.env is intentionally excluded, see .dockerignore).

# Expose port
EXPOSE 8080

# Run with OpenTelemetry auto-instrumentation
CMD ["opentelemetry-instrument", "python", "src/social_media_planner/crew.py"]
