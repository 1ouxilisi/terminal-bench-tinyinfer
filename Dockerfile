FROM python:3.11-slim

WORKDIR /app
COPY repo /app/repo
WORKDIR /app/repo

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# No pip install: the task and its tests use only the standard library.
CMD ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]
