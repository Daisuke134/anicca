FROM python:3.12-slim-bookworm
WORKDIR /workspace
RUN useradd -m solver && chown solver:solver /workspace
COPY --chmod=0444 artifacts.json /workspace/artifacts.json
