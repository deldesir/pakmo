#Requires -Version 5.1

<#
.SYNOPSIS
    Sets up the Pakmo non-Docker development environment on Windows.
.DESCRIPTION
    This script automates the following steps:
    1. Checks prerequisites (Python 3.9+, pip, venv).
    2. Creates a Python virtual environment in a 'venv' directory.
    3. Installs Python dependencies from 'requirements.txt'.
    4. Configures an '.env' file based on '.env.example'.
    5. Initializes the database and applies migrations.
    6. Provides next steps for running the application.
.NOTES
    To run this script, you might need to adjust your PowerShell execution policy.
    For example, in a PowerShell terminal, run:
    Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
    Then, execute this script with: .\setup.ps1
#>

Write-Host "Starting Pakmo Non-Docker Development Environment Setup for Windows..."
Write-Host "--------------------------------------------------------------------"

# --- Helper Functions ---
function Test-CommandExists {
    param (
        [string]$CommandName
    )
    return (Get-Command $CommandName -ErrorAction SilentlyContinue) -ne $null
}

function Get-PythonVersion {
    try {
        $versionString = (python3 --version 2>&1).Trim()
        if ($versionString -match "Python (\d+\.\d+\.\d+)") {
            return $Matches[1]
        }
        return $null
    }
    catch {
        return $null
    }
}

# --- 1. Check Prerequisites ---
Write-Host "`nStep 1: Checking prerequisites..."

# Check Python 3.9+
Write-Host -NoNewline "Checking for Python 3.9+... "
if (Test-CommandExists "python3") {
    $pythonVersion = Get-PythonVersion
    if ($pythonVersion) {
        $versionParts = $pythonVersion.Split('.')
        $major = [int]$versionParts[0]
        $minor = [int]$versionParts[1]

        if (($major -lt 3) -or ($major -eq 3 -and $minor -lt 9)) {
            Write-Host "Failed. Found Python $pythonVersion. Version 3.9 or higher is required." -ForegroundColor Red
            Write-Host "Please install or update Python 3.9+ and try again."
            exit 1
        } else {
            Write-Host "OK (Found Python $pythonVersion)" -ForegroundColor Green
        }
    } else {
        Write-Host "Failed. Could not determine Python version." -ForegroundColor Red
        Write-Host "Please ensure Python 3.9+ is installed and in your PATH."
        exit 1
    }
} else {
    Write-Host "Failed. 'python3' command not found." -ForegroundColor Red
    Write-Host "Please install Python 3.9+ and ensure it's in your PATH."
    exit 1
}

# Check pip (usually comes with Python)
Write-Host -NoNewline "Checking for pip... "
if (Test-CommandExists "pip") {
    Write-Host "OK" -ForegroundColor Green
} else {
    Write-Host "Failed. 'pip' command not found." -ForegroundColor Red
    Write-Host "pip should be included with your Python installation. Please check your Python setup."
    exit 1
}

# Check venv
Write-Host -NoNewline "Checking for Python venv module... "
try {
    $null = python3 -m venv -h 2>&1
    Write-Host "OK" -ForegroundColor Green
}
catch {
    Write-Host "Failed. Python venv module not found or not functional." -ForegroundColor Red
    Write-Host "This module is usually included with Python. Please check your Python installation."
    exit 1
}
Write-Host "Prerequisites check complete."

# --- 2. Create Virtual Environment ---
$VenvDir = "venv"
Write-Host "`nStep 2: Creating Python virtual environment..."
if (Test-Path $VenvDir) {
    Write-Host "Virtual environment '$VenvDir' already exists."
    $recreateVenv = Read-Host "Do you want to remove and recreate it? (y/N)"
    if ($recreateVenv -eq 'y') {
        Write-Host "Removing existing virtual environment..."
        Remove-Item -Recurse -Force $VenvDir
        python3 -m venv $VenvDir
        Write-Host "Virtual environment created." -ForegroundColor Green
    } else {
        Write-Host "Using existing virtual environment."
    }
} else {
    python3 -m venv $VenvDir
    Write-Host "Virtual environment created." -ForegroundColor Green
}

Write-Host "To activate the virtual environment in PowerShell, run: .\$VenvDir\Scripts\Activate.ps1"
Write-Host "To activate in CMD, run: $VenvDir\Scripts\activate.bat"
Write-Host "(This script will attempt to use the venv Python for subsequent steps directly)."
$PythonExe = Join-Path -Path (Get-Location) -ChildPath (Join-Path $VenvDir "Scripts\python3.exe")
$PipExe = Join-Path -Path (Get-Location) -ChildPath (Join-Path $VenvDir "Scripts\pip.exe")
$FlaskExe = Join-Path -Path (Get-Location) -ChildPath (Join-Path $VenvDir "Scripts\flask.exe")


# --- 3. Install Dependencies ---
Write-Host "`nStep 3: Installing Python dependencies from requirements.txt..."
$RequirementsFile = "requirements.txt"
if (Test-Path $RequirementsFile) {
    try {
        Invoke-Expression "$PipExe install -r $RequirementsFile"
        Write-Host "Dependencies installed." -ForegroundColor Green
    }
    catch {
        Write-Host "Error installing dependencies. Please check the output above." -ForegroundColor Red
        Write-Host "Ensure your virtual environment is active or try running '$PipExe install -r $RequirementsFile' manually after activating."
        exit 1
    }
} else {
    Write-Host "Error: requirements.txt not found. Make sure you are in the project root directory." -ForegroundColor Red
    exit 1
}

# --- 4. Configure .env file ---
Write-Host "`nStep 4: Configuring .env file..."
$EnvFile = ".env"
$EnvExampleFile = ".env.example"

if (-not (Test-Path $EnvExampleFile)) {
    Write-Host "Error: $EnvExampleFile not found. Cannot create .env file." -ForegroundColor Red
    exit 1
}

if (Test-Path $EnvFile) {
    Write-Host ".env file already exists."
    $overwriteEnv = Read-Host "Do you want to overwrite it with values from $EnvExampleFile and interactive prompts? (y/N)"
    if ($overwriteEnv -ne 'y') {
        Write-Host "Skipping .env configuration. Please ensure your existing .env is correctly configured."
        # Attempt to run migrations if user skips .env overwrite, assuming flask is available
        Write-Host "`nStep 5: Initializing database and applying migrations (with existing .env)..."
        if (Test-CommandExists $FlaskExe) {
            try {
                Invoke-Expression "$FlaskExe db upgrade"
                Write-Host "Database migrations applied." -ForegroundColor Green
            } catch {
                Write-Host "Error applying database migrations. Check Flask configuration and database connectivity." -ForegroundColor Red
            }
        } else {
            Write-Host "Flask command not found in venv. Skipping migrations. Activate venv and run 'flask db upgrade' manually." -ForegroundColor Yellow
        }
        Write-Host "`n--------------------------------------------------------"
        Write-Host "Setup partially complete (used existing .env)!"
        Write-Host "--------------------------------------------------------"
        Write-Host "`nNext Steps:"
        Write-Host "1. Activate virtual environment:"
        Write-Host "   In PowerShell: .\$VenvDir\Scripts\Activate.ps1"
        Write-Host "   In CMD: $VenvDir\Scripts\activate.bat"
        Write-Host "2. Create an admin user (if you haven't already):"
        Write-Host "   $FlaskExe create-admin <your_email> <first_name> <last_name> <password> --department_name=""Administration"""
        Write-Host "3. Run the Flask application:"
        Write-Host "   $FlaskExe run --host=0.0.0.0 --port=5000"
        exit 0
    }
}

Copy-Item $EnvExampleFile $EnvFile -Force
Write-Host ".env file created/overwritten from $EnvExampleFile."

Write-Host "Configuring .env variables..."

# SECRET_KEY
Write-Host -NoNewline "Generating SECRET_KEY... "
$SecretKey = try { Invoke-Expression "$PythonExe -c 'import secrets; print(secrets.token_hex(24))'" } catch { "GENERATED_KEY_ERROR_PLEASE_REPLACE" }
(Get-Content $EnvFile) | ForEach-Object { $_ -replace "^SECRET_KEY=.*", "SECRET_KEY=$SecretKey" } | Set-Content $EnvFile
Write-Host "OK" -ForegroundColor Green

# FLASK_APP
(Get-Content $EnvFile) | ForEach-Object { $_ -replace "^FLASK_APP=.*", "FLASK_APP=wsgi:app" } | Set-Content $EnvFile
Write-Host "FLASK_APP set to wsgi:app."

# FLASK_ENV
(Get-Content $EnvFile) | ForEach-Object { $_ -replace "^FLASK_ENV=.*", "FLASK_ENV=development" } | Set-Content $EnvFile
Write-Host "FLASK_ENV set to development."

# DEBUG
(Get-Content $EnvFile) | ForEach-Object { $_ -replace "^DEBUG=.*", "DEBUG=True" } | Set-Content $EnvFile
Write-Host "DEBUG set to True."

# DATABASE_URL
Write-Host "`nDatabase Configuration:"
Write-Host "The application can use SQLite (default, easy setup) or PostgreSQL."
$useSqlite = Read-Host "Do you want to use SQLite? (Y/n)"
if ($useSqlite -eq 'n') {
    Write-Host "You chose PostgreSQL. Please ensure PostgreSQL is installed and a database/user is created."
    $defaultDbUrl = "postgresql://course_user:course_password@localhost:5432/course_db"
    $dbUrl = Read-Host "Enter your PostgreSQL DATABASE_URL (e.g., postgresql://user:pass@host:port/dbname) [default: $defaultDbUrl]"
    if ([string]::IsNullOrWhiteSpace($dbUrl)) { $dbUrl = $defaultDbUrl }

    (Get-Content $EnvFile) | ForEach-Object {
        if ($_ -match "^# DATABASE_URL=.*" -or $_ -match "^DATABASE_URL=.*") { # Handle if commented or not
            "DATABASE_URL=$dbUrl"
        } else {
            $_
        }
    } | Set-Content $EnvFile
    Write-Host "DATABASE_URL set to: $dbUrl"
} else {
    (Get-Content $EnvFile) | ForEach-Object {
        if ($_ -match "^DATABASE_URL=.*") {
            "# DATABASE_URL=postgresql://course_user:course_password@db:5432/course_db # Using SQLite, this is commented out"
        } elseif ($_ -match "^POSTGRES_USER=.*") {
            "# POSTGRES_USER=course_user"
        } elseif ($_ -match "^POSTGRES_PASSWORD=.*") {
            "# POSTGRES_PASSWORD=course_password"
        } elseif ($_ -match "^POSTGRES_DB=.*") {
            "# POSTGRES_DB=course_db"
        }
         else {
            $_
        }
    } | Set-Content $EnvFile
    Write-Host "DATABASE_URL commented out to use default SQLite (instance/pakmo_app.db)."
    Write-Host "PostgreSQL specific variables (POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB) also commented out if present."
}

# Comment out Redis related variables
Write-Host "`nCommenting out Redis-related variables (REDIS_URL, CELERY_BROKER_URL, CELERY_RESULT_BACKEND) as they are no longer used by the core app."
(Get-Content $EnvFile) | ForEach-Object {
    if ($_ -match "^REDIS_URL=.*") {
        "# $_ # Celery removed"
    } elseif ($_ -match "^CELERY_BROKER_URL=.*") {
        "# $_ # Celery removed"
    } elseif ($_ -match "^CELERY_RESULT_BACKEND=.*") {
        "# $_ # Celery removed"
    } else {
        $_
    }
} | Set-Content $EnvFile
Write-Host ".env file configuration complete."

# --- 5. Initialize Database & Apply Migrations ---
Write-Host "`nStep 5: Initializing database and applying migrations..."
if (Test-Path $FlaskExe) {
    Write-Host "Attempting to run: $FlaskExe db upgrade"
    try {
        Invoke-Expression "$FlaskExe db upgrade"
        Write-Host "Database migrations applied successfully." -ForegroundColor Green
    } catch {
        Write-Host "Error applying database migrations. Details:" -ForegroundColor Red
        Write-Host ($Error[0].Exception | Format-List -Force | Out-String) -ForegroundColor Red
        Write-Host "Please ensure your .env file is correctly configured (especially DATABASE_URL if using PostgreSQL)."
        Write-Host "You may need to activate the virtual environment (.\$VenvDir\Scripts\Activate.ps1) and run '$FlaskExe db upgrade' manually."
    }
} else {
    Write-Host "Error: $FlaskExe not found. This is unexpected after dependency installation." -ForegroundColor Red
    Write-Host "Please activate the virtual environment (.\$VenvDir\Scripts\Activate.ps1) and run 'flask db upgrade' manually."
    exit 1
}

Write-Host "`n--------------------------------------------------------"
Write-Host "Setup Complete!"
Write-Host "--------------------------------------------------------"
Write-Host "`nNext Steps:"
Write-Host "1. Activate virtual environment (if you open a new terminal):"
Write-Host "   In PowerShell: .\$VenvDir\Scripts\Activate.ps1"
Write-Host "   In CMD:         $VenvDir\Scripts\activate.bat"
Write-Host "2. Create an admin user (replace placeholders with your actual details):"
Write-Host "   Example: $FlaskExe create-admin admin@example.com Admin User securepass123 --department_name=""Administration"""
Write-Host "   (Run this after activating the venv if the command above isn't found)"
Write-Host "3. Run the Flask application:"
Write-Host "   $FlaskExe run --host=0.0.0.0 --port=5000"
Write-Host "   (Run this after activating the venv if the command above isn't found)"

exit 0
