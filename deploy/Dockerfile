FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PYTHONIOENCODING=utf-8 \
    FIELDKIT_ROOT=/app \
    AVS_HEADLESS=1 \
    AVS_HOST=0.0.0.0 \
    AVS_PORT=8000

RUN useradd -m -u 1000 aethervault && mkdir -p /app && chown -R aethervault:aethervault /app
WORKDIR /app

# Copy pinned lockfile first for optimal Docker layer caching
COPY --chown=aethervault:aethervault requirements.lock.txt ./

# Install headless runtime core dependencies pinned via requirements.lock.txt (no GUI/pyautogui in container)
RUN pip install --no-cache-dir -c requirements.lock.txt \
    fastapi uvicorn python-multipart pymupdf huggingface_hub \
    ddgs spotipy requests pillow psutil beautifulsoup4 reportlab cryptography

# Optional: uncomment to bake CPU llama-cpp-python wheel for local offline GGUF inference inside container
# RUN pip install --no-cache-dir llama-cpp-python --only-binary=llama-cpp-python --index-url https://abetlen.github.io/llama-cpp-python/whl/cpu

COPY --chown=aethervault:aethervault . .
USER aethervault
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=3)" || exit 1

CMD ["python", "assistant_server.py", "--headless"]
