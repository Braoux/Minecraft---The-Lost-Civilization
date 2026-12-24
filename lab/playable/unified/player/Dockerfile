FROM eclipse-temurin:21-jdk-noble
RUN apt-get update && apt-get install -y --no-install-recommends python3 ca-certificates && rm -rf /var/lib/apt/lists/* \
    && groupadd -g 10000 tlc && useradd -u 10000 -g 10000 -m tlc \
    && mkdir -p /opt/tlc /data && chown tlc:tlc /opt/tlc /data
COPY --chown=10000:10000 source /opt/tlc/source
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10000:10000
WORKDIR /opt/tlc
RUN python3 /opt/tlc/source/lab/playable/unified/player/lab.py prepare
ENTRYPOINT ["python3","/opt/tlc/source/lab/playable/unified/player/lab.py"]
CMD ["play"]
