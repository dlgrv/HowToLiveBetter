FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
RUN apt-get update && apt-get install -y --no-install-recommends git make nodejs shellcheck
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir --only-binary=:all: \
    pytest==9.1.1 ruff==0.16.9 PyYAML==6.0.3 djlint==1.46.2 yamllint==1.38.0 \
    markdown-it-py==4.2.0 linkify-it-py==2.2.0
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTEST_ADDOPTS=-q
USER 65042:65042
WORKDIR /tmp
COPY build.sh /opt/build.sh
ENTRYPOINT ["/bin/bash", "/opt/build.sh"]
