FROM python:3.10-slim
ARG INSTALL_SDK=0
# Pinned commit of the official SDK the Go2 driver was written against.
ARG SDK_REF=814556d15970dd2ecf1c9984e845ca02ab07e206
WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends git iputils-ping iproute2 \
    && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
COPY app ./app
COPY scripts ./scripts
RUN pip install --no-cache-dir .
RUN if [ "$INSTALL_SDK" = "1" ]; then \
      pip install --no-cache-dir numpy opencv-python-headless "cyclonedds==0.10.2" \
      && pip install --no-cache-dir --no-deps "git+https://github.com/unitreerobotics/unitree_sdk2_python.git@${SDK_REF}"; \
    fi
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
