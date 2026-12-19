FROM debian:bookworm-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      fortune-mod fortunes-min cowsay netcat-openbsd tini \
 && rm -rf /var/lib/apt/lists/*

ENV PATH="/usr/games:${PATH}"

COPY --chmod=755 wisecow.sh /opt/wisecow.sh

WORKDIR /tmp
USER 10001
EXPOSE 4499

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["/opt/wisecow.sh"]
