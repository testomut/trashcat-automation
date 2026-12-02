// TrashCat test pipeline (declarative). Written for a Windows agent with an interactive desktop session:
// the game pauses itself when it loses window focus (GameState.OnApplicationFocus), so the agent must run as
// a logged-in user, not as a Windows service, and nothing else may take focus during e2e stages.
//
// Agent prerequisites (not installed by the pipeline): Python 3.10+, Git, Git Bash, Unity 2021.3.45f2 (only if
// BUILD_GAME=true), Allure Jenkins plugin; for SDK 2.x also AltTester Desktop with its licence activated.
// Licence keys never live in this repo or in the job config.
//
// SDK lines (see docs/KnownLimitations.md):
//   1.8.2 - the instrumented game is the AltTester server itself (listens on ALTTESTER_PORT); driver 1.8.2.
//   2.3.0 - tests and game connect to AltTester Server inside AltTester Desktop (licence); driver 2.3.0.
// The framework is the same for both; only the installed driver and what is started differ.
//
// Parallel runs: one AltTester Lite connection drives one game. Parallel stages need one agent (or one game
// instance + AltTester connection + app name) per branch; pytest-xdist on one agent does NOT isolate games.
//
// Status: written and reviewed, not executed on a Jenkins instance (no Windows agent with a desktop session).

pipeline {
    agent { label 'windows-unity' }

    parameters {
        choice(name: 'ALTTESTER_SDK', choices: ['1.8.2', '2.3.0'], description: 'SDK the build is instrumented with')
        booleanParam(name: 'RUN_LONG', defaultValue: false, description: 'Also run tests marked long (endurance, game restart)')
        booleanParam(name: 'BUILD_GAME', defaultValue: false, description: 'Rebuild TrashCat with Unity before testing')
        string(name: 'GAME_EXE', defaultValue: 'C:\\trashcat\\TrashCatBuild\\TrashCat.exe', description: 'Instrumented TrashCat build')
        string(name: 'ALTTESTER_DESKTOP', defaultValue: 'C:\\Program Files\\AltTesterDesktop\\AltTesterDesktop.exe', description: 'AltTester Desktop executable (SDK 2.x only)')
        string(name: 'ALTTESTER_PORT', defaultValue: '13000', description: 'Port baked into the build')
    }

    options {
        timestamps()
        timeout(time: 90, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        ALTTESTER_HOST = '127.0.0.1'
        ALTTESTER_PORT = "${params.ALTTESTER_PORT}"
        TRASHCAT_EXE = "${params.GAME_EXE}"
        PYTHONUNBUFFERED = '1'
    }

    stages {
        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Install') {
            steps {
                script {
                    // The driver line must match the SDK in the build: AltTester-Driver 1.8.2 or 2.3.0.
                    def requirements = params.ALTTESTER_SDK == '1.8.2' ? 'requirements-sdk1.txt' : 'requirements.txt'
                    bat 'python -m venv .venv'
                    bat ".venv\\Scripts\\pip install -r ${requirements} \"ruff>=0.8\" \"mypy>=1.13\""
                }
            }
        }

        stage('Static analysis') {
            steps {
                bat '.venv\\Scripts\\ruff check .'
                bat '.venv\\Scripts\\mypy .'
                bat '.venv\\Scripts\\pytest tests/unit -q --junitxml=artifacts/junit-unit.xml'
            }
        }

        stage('Build game') {
            when { expression { params.BUILD_GAME } }
            steps {
                script {
                    bat(params.ALTTESTER_SDK == '1.8.2'
                        ? 'bash scripts/build_trashcat_windows_sdk1.sh'
                        : 'bash scripts/build_trashcat_windows.sh')
                }
            }
        }

        stage('Start AltTester and game') {
            steps {
                script {
                    if (params.ALTTESTER_SDK != '1.8.2') {
                        // SDK 2.x: AltTester Desktop must already be licensed on the agent; it starts its server.
                        bat "start \"\" \"${params.ALTTESTER_DESKTOP}\""
                    }
                    // SDK 1.8.2: nothing else to start, the game itself listens on ALTTESTER_PORT.
                    bat "start \"\" \"${params.GAME_EXE}\" -screen-width 1280 -screen-height 720 -screen-fullscreen 0"
                    // Readiness is checked by the connection test (it waits up to ALTTESTER_CONNECT_TIMEOUT).
                }
            }
        }

        stage('Smoke') {
            steps {
                bat '.venv\\Scripts\\pytest --run-e2e -m smoke --alluredir=allure-results --junitxml=artifacts/junit-smoke.xml'
            }
        }

        stage('Regression') {
            // Smoke failing stops the pipeline before this stage: no point driving a game that does not start.
            steps {
                script {
                    def marks = params.RUN_LONG
                        ? 'gameplay or regression or performance'
                        : '(gameplay or regression or performance) and not long'
                    bat ".venv\\Scripts\\pytest --run-e2e -m \"${marks}\" --alluredir=allure-results --junitxml=artifacts/junit-regression.xml"
                }
            }
        }
    }

    post {
        always {
            allure includeProperties: false, results: [[path: 'allure-results']]
            junit allowEmptyResults: true, testResults: 'artifacts/junit-*.xml'
            archiveArtifacts allowEmptyArchive: true, artifacts: 'artifacts/**/*'
        }
        cleanup {
            bat 'taskkill /IM TrashCat.exe /F /T || exit 0'
            bat 'taskkill /IM AltTesterDesktop.exe /F /T || exit 0'
        }
    }
}
