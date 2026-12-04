FROM cgr.dev/chainguard/python:latest@sha256:c6da66393406dfa90888084fa65710e7dec476370d108b1a40a7c4ee4bac7a51
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY --chown=65532:65532 src/app.py src/health.py /app/
USER 65532:65532
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD ["/usr/bin/python", "/app/health.py"]
ENTRYPOINT ["/usr/bin/python"]
CMD ["/app/app.py"]
