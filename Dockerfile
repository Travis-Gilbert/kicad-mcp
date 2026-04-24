FROM kicad/kicad:9.0
USER root
RUN apt-get update && apt-get install -y python3-pip openjdk-17-jre-headless curl && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /opt/freerouting && \
    curl -L -o /opt/freerouting/freerouting-executable.jar \
    https://github.com/freerouting/freerouting/releases/download/v2.1.0/freerouting-2.1.0.jar
WORKDIR /app
COPY pyproject.toml ./
RUN pip install --break-system-packages -e . && pip install --break-system-packages kikit
COPY src/ ./src/
COPY tests/ ./tests/
ENV PYTHONPATH=/app
EXPOSE 8080
CMD ["uvicorn", "src.server:app", "--host", "0.0.0.0", "--port", "8080"]
