pipeline {
    agent any

    options { disableConcurrentBuilds() }
    triggers { githubPush() }

    environment {
        IMAGE = 'fa23-bse-029-portal'
        HOST_PORT = '5000'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.GIT_SHA = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = "${env.BUILD_NUMBER}-${env.GIT_SHA.take(7)}"
                }
                sh 'rm -rf reports && mkdir -p reports'
            }
        }

        stage('Docker Versions') {
            steps {
                sh 'docker version'
                sh 'docker compose version'
            }
        }

        stage('Build') {
            steps {
                sh 'docker build -t $IMAGE:$IMAGE_TAG .'
            }
        }

        stage('Test with Docker') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        name=portal-test-$BUILD_NUMBER
                        rc=0
                        docker run --name $name $IMAGE:$IMAGE_TAG \
                            python -m pytest -v -p no:cacheprovider --junitxml=/tmp/docker.xml -o junit_suite_name=docker-run || rc=$?
                        docker cp $name:/tmp/docker.xml reports/docker.xml
                        docker rm -f $name
                        exit $rc
                    '''
                }
            }
        }

        stage('Test with Compose') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        name=portal-compose-test-$BUILD_NUMBER
                        rc=0
                        docker compose run --name $name tests \
                            python -m pytest -v -p no:cacheprovider --junitxml=/tmp/compose.xml -o junit_suite_name=compose || rc=$?
                        docker cp $name:/tmp/compose.xml reports/compose.xml
                        docker rm -f $name
                        exit $rc
                    '''
                }
            }
        }

        stage('Push to Docker Hub') {
            when { expression { currentBuild.currentResult == 'SUCCESS' } }
            steps {
                script {
                    // The token lives only in the Jenkins credentials store. Skip if it is not added yet.
                    try {
                        withCredentials([usernamePassword(credentialsId: 'dockerhub',
                                usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                            sh '''
                                set +x
                                export DOCKER_CONFIG=$(mktemp -d)
                                echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                                docker tag $IMAGE:$IMAGE_TAG "$DH_USER/$IMAGE:$GIT_SHA"
                                docker push "$DH_USER/$IMAGE:$GIT_SHA"
                                docker logout
                                rm -rf "$DOCKER_CONFIG"
                            '''
                        }
                    } catch (Exception e) {
                        if (!e.message?.contains("Could not find credentials")) { throw e }
                        echo 'Docker Hub credential "dockerhub" is not configured, push skipped.'
                    }
                }
            }
        }

        stage('Deploy') {
            when { expression { currentBuild.currentResult == 'SUCCESS' } }
            steps {
                sh 'docker compose up -d --no-build portal'
            }
        }

        stage('Health Check') {
            when { expression { currentBuild.currentResult == 'SUCCESS' } }
            steps {
                sh '''
                    state=starting
                    for i in $(seq 1 30); do
                        state=$(docker inspect -f '{{.State.Health.Status}}' fa23-bse-029-portal)
                        echo "Attempt $i: $state"
                        [ "$state" = healthy ] && break
                        sleep 2
                    done
                    if [ "$state" != healthy ]; then
                        docker logs fa23-bse-029-portal
                        exit 1
                    fi
                    curl -fsS http://host.docker.internal:$HOST_PORT/health
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'reports/*.xml'
            sh 'docker rm -f portal-test-$BUILD_NUMBER portal-compose-test-$BUILD_NUMBER >/dev/null 2>&1 || true'
        }
    }
}
