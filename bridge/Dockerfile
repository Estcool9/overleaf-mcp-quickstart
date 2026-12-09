FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY bridge.py auto_link.py /app/
USER 65532:65532
EXPOSE 8012
CMD ["python", "/app/bridge.py"]
