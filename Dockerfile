FROM python:3.12-alpine
WORKDIR /app
COPY server.py .
RUN mkdir /data && adduser -D app && chown app:app /data
USER app
ENV PORT=8765 DATA_FILE=/data/palettes.json PYTHONUNBUFFERED=1
EXPOSE 8765
CMD ["python", "server.py"]
