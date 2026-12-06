// Pipeline DevSecOps de SecureDev - EV3 OCY1102
// Etapas: Checkout/Trazabilidad -> Build -> Pruebas unitarias -> SAST (Bandit)
//         -> SCA (pip-audit) -> Deploy -> DAST (OWASP ZAP) -> Monitorización
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
        timeout(time: 60, unit: 'MINUTES')
    }

    // Revisión continua: consulta GitHub cada 5 minutos y ejecuta el
    // pipeline ante cada commit nuevo (los webhooks no llegan a localhost).
    triggers { pollSCM('H/5 * * * *') }

    parameters {
        booleanParam(name: 'FAIL_ON_VULN_DEPS', defaultValue: true,
            description: 'Detener el pipeline si pip-audit encuentra dependencias con CVE conocidas')
    }

    environment {
        APP_NAME       = 'securedev-app'
        VULN_APP_NAME  = 'securedev-vuln-app'
        DOCKER_NETWORK = 'securedev-net'
        ZAP_IMAGE      = 'ghcr.io/zaproxy/zaproxy:stable'
        ZAP_VOLUME     = 'zap-reports'
        ZAP_DIR        = '/zap-reports'
    }

    stages {
        stage('Checkout y trazabilidad') {
            steps {
                checkout scm
                script {
                    env.GIT_SHORT = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = "${env.BUILD_NUMBER}-${env.GIT_SHORT}"
                    currentBuild.description = "commit ${env.GIT_SHORT}"
                }
                sh '''
                    rm -rf reports && mkdir -p reports
                    {
                      echo "job=$JOB_NAME"
                      echo "build=$BUILD_NUMBER"
                      echo "fecha_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
                      echo "repositorio=$GIT_URL"
                      echo "rama=$GIT_BRANCH"
                      echo "commit=$GIT_COMMIT"
                      echo "imagen=$APP_NAME:$IMAGE_TAG"
                      echo "ultimo_commit=$(git log -1 --pretty='%an | %ad | %s' --date=iso)"
                    } | tee reports/build-info.txt
                '''
            }
        }

        stage('Build') {
            steps {
                sh '''
                    docker build --pull \
                      --label org.opencontainers.image.revision=$GIT_COMMIT \
                      --label org.opencontainers.image.source=$GIT_URL \
                      --label securedev.jenkins.build=$BUILD_NUMBER \
                      -t $APP_NAME:$IMAGE_TAG -t $APP_NAME:latest .
                    docker build -t $VULN_APP_NAME:$IMAGE_TAG -f vulnerable/Dockerfile vulnerable
                    docker image inspect $APP_NAME:$IMAGE_TAG --format '{{.Id}}' | tee reports/image-id.txt
                '''
            }
        }

        stage('Pruebas unitarias y de seguridad') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install -q --upgrade pip
                    pip install -q -r requirements.txt -r requirements-dev.txt
                    pytest -v --junitxml=reports/junit.xml
                '''
            }
            post {
                always { junit allowEmptyResults: true, testResults: 'reports/junit.xml' }
            }
        }

        stage('SAST - Bandit') {
            steps {
                sh '''
                    . .venv/bin/activate
                    mkdir -p reports/bandit
                    # Línea base: código original (informativo, no bloquea)
                    bandit -r vulnerable -f json -o reports/bandit/bandit-vulnerable.json || true
                    bandit -r vulnerable -f html -o reports/bandit/bandit-vulnerable.html || true
                    bandit -r vulnerable || true
                    # Código corregido: reportes + control de calidad (quality gate)
                    bandit -r app -f json -o reports/bandit/bandit-app.json || true
                    bandit -r app -f html -o reports/bandit/bandit-app.html || true
                    echo "Quality gate: falla si hay hallazgos de severidad MEDIA o ALTA en app/"
                    bandit -r app -ll
                '''
            }
        }

        stage('SCA - Dependencias (pip-audit)') {
            steps {
                sh '''
                    . .venv/bin/activate
                    mkdir -p reports/sca
                    pip-audit -r requirements.txt -f json -o reports/sca/pip-audit.json || true
                    pip-audit -r requirements.txt -f cyclonedx-json -o reports/sca/sbom-cyclonedx.json || true
                    if [ "$FAIL_ON_VULN_DEPS" = "true" ]; then
                      pip-audit -r requirements.txt --desc on
                    else
                      pip-audit -r requirements.txt --desc on || echo "AVISO: dependencias vulnerables (no bloqueante)"
                    fi
                '''
            }
        }

        stage('Deploy (producción local)') {
            steps {
                sh '''
                    docker rm -f $APP_NAME || true
                    docker run -d --name $APP_NAME \
                      --network $DOCKER_NETWORK -p 127.0.0.1:8000:8000 \
                      --restart unless-stopped \
                      --read-only --tmpfs /tmp \
                      --cap-drop ALL --security-opt no-new-privileges:true \
                      --memory 256m --pids-limit 100 \
                      --label securedev.commit=$GIT_COMMIT \
                      $APP_NAME:$IMAGE_TAG
                    for i in $(seq 1 30); do
                      if curl -fsS http://$APP_NAME:8000/health; then echo; echo "App desplegada OK"; exit 0; fi
                      sleep 2
                    done
                    docker logs $APP_NAME
                    exit 1
                '''
            }
        }

        stage('DAST - OWASP ZAP') {
            steps {
                sh '''
                    docker rm -f $VULN_APP_NAME || true
                    docker run -d --name $VULN_APP_NAME --network $DOCKER_NETWORK $VULN_APP_NAME:$IMAGE_TAG
                    for i in $(seq 1 30); do curl -fsS -o /dev/null http://$VULN_APP_NAME:5000/ && break; sleep 2; done

                    chmod 777 $ZAP_DIR
                    rm -f $ZAP_DIR/*
                    cp zap/zap-rules.tsv $ZAP_DIR/

                    echo "== ZAP 1/2: línea base sobre el código ORIGINAL vulnerable (no bloquea) =="
                    docker run --rm --network $DOCKER_NETWORK -v $ZAP_VOLUME:/zap/wrk:rw $ZAP_IMAGE \
                      zap-full-scan.py -t "http://$VULN_APP_NAME:5000/?input=test" -c zap-rules.tsv \
                      -r zap-vulnerable.html -J zap-vulnerable.json -w zap-vulnerable.md -m 1 -I || true

                    echo "== ZAP 2/2: app CORREGIDA desplegada (quality gate) =="
                    set +e
                    docker run --rm --network $DOCKER_NETWORK -v $ZAP_VOLUME:/zap/wrk:rw $ZAP_IMAGE \
                      zap-full-scan.py -t "http://$APP_NAME:8000/?input=test" -c zap-rules.tsv \
                      -r zap-app.html -J zap-app.json -w zap-app.md -m 1 -I
                    ZAP_RC=$?
                    set -e

                    mkdir -p reports/zap
                    cp $ZAP_DIR/zap-* reports/zap/ || true
                    docker rm -f $VULN_APP_NAME || true

                    if [ "$ZAP_RC" -ne 0 ]; then
                      echo "ZAP terminó con código $ZAP_RC (1 = alertas marcadas FAIL en zap-rules.tsv)"
                      exit 1
                    fi
                    echo "ZAP: la app corregida no presenta alertas bloqueantes"
                '''
            }
        }

        stage('Monitorización') {
            steps {
                sh '''
                    mkdir -p reports/monitoring
                    for i in $(seq 1 20); do
                      curl -s -G http://prometheus:9090/api/v1/query \
                        --data-urlencode 'query=up{job="securedev-app"}' > reports/monitoring/prometheus-up.json
                      if grep -q '"1"\\]' reports/monitoring/prometheus-up.json; then
                        echo "Prometheus recolecta métricas de la app (up=1)"; break
                      fi
                      sleep 5
                    done
                    cat reports/monitoring/prometheus-up.json; echo
                    curl -s http://prometheus:9090/api/v1/alerts > reports/monitoring/prometheus-alerts.json || true
                    curl -s http://grafana:3000/api/health | tee reports/monitoring/grafana-health.json || true
                    echo
                    echo "Dashboard: http://localhost:3000/d/securedev/securedev-monitorizacion-de-seguridad"
                '''
            }
        }
    }

    post {
        always {
            sh 'python3 scripts/trazabilidad.py || true'
            archiveArtifacts artifacts: 'reports/**', fingerprint: true, allowEmptyArchive: true
            script {
                try {
                    publishHTML(target: [
                        reportName : 'Reportes de seguridad',
                        reportDir  : 'reports',
                        reportFiles: 'trazabilidad.html,zap/zap-app.html,zap/zap-vulnerable.html,bandit/bandit-app.html,bandit/bandit-vulnerable.html',
                        keepAll    : true, alwaysLinkToLastBuild: true, allowMissing: true
                    ])
                } catch (err) {
                    echo "HTML Publisher no disponible: ${err}"
                }
            }
        }
        success { echo "Pipeline OK: ${env.APP_NAME}:${env.IMAGE_TAG} desplegada y verificada" }
        failure { echo 'ALERTA DE SEGURIDAD/CALIDAD: el pipeline se detuvo. Revisar la etapa fallida y reports/trazabilidad.md' }
        cleanup { sh 'docker rm -f securedev-vuln-app >/dev/null 2>&1 || true' }
    }
}
