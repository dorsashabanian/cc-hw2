FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /srv
COPY app/ /srv/app/
CMD ["python", "-m", "app.server"]
