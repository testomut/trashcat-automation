// TrashCat test pipeline (declarative). Written for a Windows agent with an interactive desktop session:
// the game pauses itself when it loses window focus (GameState.OnApplicationFocus), so the agent must run as
// a logged-in user, not as a Windows service, and nothing else may take focus during e2e stages.
//
// Agent prerequisites (not installed by the pipeline): Python 3.10+, Git, Unity 2021.3.45f2 (only if
// BUILD_GAME=true), AltTester Desktop with its licence activated on that machine, Allure Jenkins plugin.
// Licence keys never live in this repo or in the job config.
//
// Parallel runs: one AltTester Lite connection drives one game. Parallel stages need one agent (or one game
// instance + AltTester connection + app name) per branch; pytest-xdist on one agent does NOT isolate games.

pipeline {
    agent { label 'windows-unity' }

    parameters {
        booleanParam(name: 'BUILD_GAME', defaultValue: false, description: 'Rebuild TrashCat with Unity before testing')
        string(name: 'GAME_EXE', defaultValue: 'C:\\trashcat\\TrashCatBuild\\TrashCat.exe', description: 'Instrumented TrashCat build')
        string(name: 'ALTTESTER_DESKTOP', defaultValue: 'C:\\Program Files\\AltTester Desktop\\AltTester Desktop.exe', description: "AltTester Desktop executable (check the install path on the agent)")
        string(name: 'ALTTESTER_PORT', defaultValue: '13000', description: 'Port baked into the build')
    }

    options {
        timestamps()
        timeout(time: 60, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        ALTTESTER_HOST = '127.0.0.1'
        ALTTESTER_PORT = "${params.ALTTESTER_PORT}"
        PYTHONUNBUFFERED = '1'
    }

    stages {
        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Install') {
            steps {
                bat 'python -m venv .venv'
                bat '.venv\\Scripts\\pip install -r requirements-dev.txt'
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
            steps { bat 'bash scripts/build_trashcat_windows.sh' }
        }

        stage('Start AltTester and game') {
            steps {
                // AltTester Desktop must already be licensed on the agent; it starts its server on launch.
                bat "start \"\" \"${params.ALTTESTER_DESKTOP}\""
                bat "start \"\" \"${params.GAME_EXE}\" -screen-width 1280 -screen-height 720 -screen-fullscreen 0"
                // Readiness is checked by the connection test below (it waits up to ALTTESTER_CONNECT_TIMEOUT).
            }
        }

        stage('Smoke') {
            steps {
                bat ".venv\\Scripts\\pytest --run-e2e -m smoke --alluredir=allure-results --junitxml=artifacts/junit-smoke.xml"
            }
        }

        stage('Regression') {
            // Smoke failing stops the pipeline before this stage: no point driving a game that does not start.
            steps {
                bat ".venv\\Scripts\\pytest --run-e2e -m \"gameplay or regression or performance\" --alluredir=allure-results --junitxml=artifacts/junit-regression.xml"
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
            bat 'taskkill /IM "AltTester Desktop.exe" /F /T || exit 0'
        }
    }
}
