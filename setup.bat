@echo off
setlocal

REM Setup.bat - Wrapper for common Pakmo development tasks on Windows CMD
REM Provides a make-like interface for CMD users.

REM --- Configuration ---
set VENV_DIR=venv
set PYTHON_EXE=%VENV_DIR%\Scripts\python.exe
set PIP_EXE=%VENV_DIR%\Scripts\pip.exe
set FLASK_EXE=%VENV_DIR%\Scripts\flask.exe
set PYTEST_EXE=%VENV_DIR%\Scripts\pytest.exe
set PS_SCRIPT=setup.ps1

REM --- Helper function to check if in venv ---
:check_venv
echo Checking for active virtual environment...
if defined VIRTUAL_ENV (
    echo Virtual environment is active: %VIRTUAL_ENV%
    goto :eof
) else (
    echo Virtual environment is NOT active.
    if exist "%VENV_DIR%\Scripts\activate.bat" (
        echo To activate it, run: %VENV_DIR%\Scripts\activate.bat
        echo Then, re-run the desired command (e.g., setup.bat run-app).
    ) else (
        echo Virtual environment not found at %VENV_DIR%.
        echo Please run 'setup.bat setup' first.
    )
)
goto :eof


REM --- Command Handling ---
if "%1"=="" (
    goto :help
)

if /I "%1"=="setup" (
    goto :run_setup_ps1
)

if /I "%1"=="run-app" (
    goto :run_app
)

if /I "%1"=="run" (
    goto :run_app
)

if /I "%1"=="test" (
    goto :run_tests
)

if /I "%1"=="activate-venv-पथ" (
    goto :show_venv_path
)

if /I "%1"=="admin-help" (
    goto :admin_help
)

echo Invalid command: %1
goto :help


REM --- Command Implementations ---

:run_setup_ps1
echo --- Running Full Environment Setup (%PS_SCRIPT%) ---
if not exist "%PS_SCRIPT%" (
    echo Error: %PS_SCRIPT% not found!
    exit /b 1
)
echo This will guide you through setting up the Python environment, dependencies, and .env file.
echo You might need to allow PowerShell script execution if you haven't before.
echo If prompted by PowerShell, you might need to type 'R' to run once.
powershell -ExecutionPolicy Bypass -File "%PS_SCRIPT%"
echo --- %PS_SCRIPT% execution finished. ---
echo.
echo If setup was successful, you can now use other commands like 'setup.bat run-app'.
echo Remember to activate the virtual environment in new terminals: %VENV_DIR%\Scripts\activate.bat
goto :eof


:run_app
echo --- Starting Flask Development Server ---
call :check_venv
if not defined VIRTUAL_ENV (
    echo Please activate the virtual environment first.
    exit /b 1
)
if not exist "%FLASK_EXE%" (
    echo Error: %FLASK_EXE% not found. Was 'setup.bat setup' completed successfully?
    exit /b 1
)
echo Starting application on http://localhost:5000 or http://0.0.0.0:5000
%FLASK_EXE% run --host=0.0.0.0 --port=5000
goto :eof


:run_tests
echo --- Running Tests ---
call :check_venv
if not defined VIRTUAL_ENV (
    echo Please activate the virtual environment first.
    exit /b 1
)
if not exist "%PYTEST_EXE%" (
    echo Error: %PYTEST_EXE% (pytest) not found in venv. Was 'setup.bat setup' completed successfully and does requirements.txt include pytest?
    exit /b 1
)
%PYTEST_EXE%
goto :eof

:show_venv_path
echo --- Virtual Environment Activation Path ---
if exist "%VENV_DIR%\Scripts\activate.bat" (
    echo To activate the virtual environment in this CMD window, run:
    echo %CD%\%VENV_DIR%\Scripts\activate.bat
    echo.
    echo After activation, your prompt should change, and you can run commands like:
    echo flask run
    echo pytest
) else (
    echo Virtual environment does not seem to be created yet in '%VENV_DIR%'.
    echo Run 'setup.bat setup' first.
)
goto :eof

:admin_help
echo --- Create Admin User Help ---
call :check_venv
if not defined VIRTUAL_ENV (
    echo Please activate the virtual environment first using '%VENV_DIR%\Scripts\activate.bat'.
    exit /b 1
)
echo To create an admin user, activate the virtual environment, then run:
echo %FLASK_EXE% create-admin ^<your_email^> ^<first_name^> ^<last_name^> ^<password^> --department_name="Administration"
echo.
echo Example:
echo %FLASK_EXE% create-admin admin@example.com Admin User securepass123 --department_name="Administration"
goto :eof


:help
echo Pakmo Windows CMD Helper (setup.bat)
echo ------------------------------------
echo Available commands:
echo.
echo   setup.bat setup
echo     - Runs the full PowerShell setup script (%PS_SCRIPT%) to prepare the
echo       development environment (creates venv, installs deps, configures .env).
echo.
echo   setup.bat run-app
echo     - Starts the Flask development server (requires venv to be active).
echo.
echo   setup.bat test
echo     - Runs automated tests using pytest (requires venv to be active).
echo.
echo   setup.bat activate-venv-path
echo     - Shows the command to activate the Python virtual environment.
echo.
echo   setup.bat admin-help
echo     - Shows help for creating an admin user.
echo.
echo Usage notes:
echo   - If 'setup' hasn't been run, or if you open a new CMD window,
echo     you may need to activate the virtual environment first using the path
echo     shown by 'setup.bat activate-venv-path'.
echo   - The 'setup' command uses PowerShell. You may need to confirm its execution.
goto :eof

endlocal
