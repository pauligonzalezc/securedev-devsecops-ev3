# Jenkins con Docker CLI y Python para ejecutar el pipeline DevSecOps.
FROM jenkins/jenkins:lts-jdk21

USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv python3-pip curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# Cliente Docker (usa el daemon del host vía /var/run/docker.sock).
COPY --from=docker:27-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:27-cli /usr/local/libexec/docker/cli-plugins /usr/local/libexec/docker/cli-plugins

# Plugins adicionales a los "sugeridos" del asistente inicial.
RUN jenkins-plugin-cli --plugins docker-workflow htmlpublisher pipeline-stage-view

USER jenkins
