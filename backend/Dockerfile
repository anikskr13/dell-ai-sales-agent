FROM scratch AS wheelhouse
COPY requirements.txt /requirements.txt

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --no-deps torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
RUN --mount=type=bind,from=wheelhouse,target=/wheels \
    if ls /wheels/*.whl >/dev/null 2>&1; then export PIP_NO_INDEX=1 PIP_FIND_LINKS=/wheels; fi && \
    pip install --no-cache-dir -r requirements.txt
COPY deploy/download_bge.py .
RUN python download_bge.py
ENV HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY . .
CMD ["sh","-c","alembic upgrade head && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
