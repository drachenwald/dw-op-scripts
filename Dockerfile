FROM python:3.15-slim-bookworm

RUN apt-get update \
 && apt-get install -y --no-install-recommends default-mysql-client \
 && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OP_DB_PASSWORD_FILE=/run/secrets/op_db_password \
    OP_BACKUP_DIR=/backups/op

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# add_events_to_op.py is left out until it's fixed (see dw-op-migration notes).
COPY backup_op.sh ./

# Same uid as the other DIS containers, so one owner fits all secret files.
RUN groupadd -g 10001 dis && useradd -M -u 10001 -g dis dis \
 && mkdir -p /backups/op && chown -R dis:dis /backups
USER dis

# One run per container start; scheduled by host cron in dw-docker (cron/crontab).
CMD ["/app/backup_op.sh"]
