@echo off
REM ADR Scanner Test API - Windows AWS Deployment Script

setlocal enabledelayedexpansion

REM Configuration
set STACK_NAME=adr-test-api-stack
set REGION=%AWS_REGION%
if "!REGION!"=="" set REGION=ap-south-1

set MOCK_SCENARIO=%MOCK_SCENARIO%
if "!MOCK_SCENARIO!"=="" set MOCK_SCENARIO=stable

set LAMBDA_MEMORY=%LAMBDA_MEMORY%
if "!LAMBDA_MEMORY!"=="" set LAMBDA_MEMORY=512

set LAMBDA_TIMEOUT=%LAMBDA_TIMEOUT%
if "!LAMBDA_TIMEOUT!"=="" set LAMBDA_TIMEOUT=30

echo.
echo ==================================================
echo ADR Scanner Test API - AWS Deployment
echo ==================================================
echo.
echo Stack Name:   %STACK_NAME%
echo Region:       %REGION%
echo Scenario:     %MOCK_SCENARIO%
echo Memory:       %LAMBDA_MEMORY% MB
echo Timeout:      %LAMBDA_TIMEOUT% s
echo.

REM Check AWS CLI
aws --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: AWS CLI not found. Please install it first.
    exit /b 1
)

REM Check required files
if not exist template.yaml (
    echo ERROR: template.yaml not found
    exit /b 1
)

REM Get AWS Account ID
for /f "tokens=*" %%i in ('aws sts get-caller-identity --query Account --output text') do set ACCOUNT_ID=%%i
echo AWS Account ID: %ACCOUNT_ID%
echo.

REM Create temp directory
set TEMP_DIR=%TEMP%\adr-test-api-%RANDOM%
if exist "%TEMP_DIR%" rmdir /s /q "%TEMP_DIR%"
mkdir "%TEMP_DIR%"

echo Packaging Lambda function...

REM Copy application files
copy app.py "%TEMP_DIR%\"
copy lambda_handler.py "%TEMP_DIR%\"
copy requirements.txt "%TEMP_DIR%\"

REM Install dependencies
echo Installing dependencies...
pip install -q -r requirements.txt -t "%TEMP_DIR%\" 2>nul

REM Create ZIP file
echo Creating deployment package...
cd "%TEMP_DIR%"

REM Use PowerShell to create ZIP (more reliable on Windows)
powershell -Command "Add-Type -AssemblyName System.IO.Compression.FileSystem; [System.IO.Compression.ZipFile]::CreateFromDirectory('.', 'C:\temp\adr-test-api-code.zip')" 2>nul

if errorlevel 1 (
    echo ERROR: Failed to create deployment package
    cd /d %CD%
    exit /b 1
)

cd /d %~dp0

set ZIP_FILE=C:\temp\adr-test-api-code.zip
for /f "tokens=*" %%i in ('powershell -Command "if (Test-Path '%ZIP_FILE%') { [math]::Round((Get-Item '%ZIP_FILE%').Length / 1MB, 1) }"') do set ZIP_SIZE=%%i

echo Package created: %ZIP_SIZE% MB
echo.

REM Upload to S3
set BUCKET_NAME=adr-test-api-code-%ACCOUNT_ID%
echo Uploading to S3...

aws s3api create-bucket ^
    --bucket %BUCKET_NAME% ^
    --region %REGION% ^
    --create-bucket-configuration LocationConstraint=%REGION% 2>nul

aws s3 cp "%ZIP_FILE%" "s3://%BUCKET_NAME%/adr-test-api-code.zip" --region %REGION%
if errorlevel 1 (
    echo ERROR: Failed to upload to S3
    exit /b 1
)

echo Upload complete
echo.

REM Deploy CloudFormation stack
echo Deploying CloudFormation stack...
echo.

aws cloudformation deploy ^
    --template-file template.yaml ^
    --stack-name %STACK_NAME% ^
    --region %REGION% ^
    --parameter-overrides ^
        MockScenario=%MOCK_SCENARIO% ^
        LambdaMemory=%LAMBDA_MEMORY% ^
        LambdaTimeout=%LAMBDA_TIMEOUT% ^
    --capabilities CAPABILITY_IAM ^
    --no-fail-on-empty-changeset

if errorlevel 1 (
    echo ERROR: CloudFormation deployment failed
    exit /b 1
)

echo.
echo Retrieving stack outputs...

REM Get API Endpoint
for /f "tokens=*" %%i in ('aws cloudformation describe-stacks --stack-name %STACK_NAME% --region %REGION% --query "Stacks[0].Outputs[?OutputKey==`APIEndpoint`].OutputValue" --output text') do set API_ENDPOINT=%%i

REM Get Lambda ARN
for /f "tokens=*" %%i in ('aws cloudformation describe-stacks --stack-name %STACK_NAME% --region %REGION% --query "Stacks[0].Outputs[?OutputKey==`LambdaFunctionArn`].OutputValue" --output text') do set LAMBDA_ARN=%%i

REM Extract Lambda function name
for /f "tokens=1 delims=:" %%i in ('echo %LAMBDA_ARN%') do (
    for /f "tokens=*" %%j in ('echo %LAMBDA_ARN%') do (
        for %%k in (%%j) do set LAMBDA_FUNCTION=%%k
    )
)

REM Simpler extraction
for /f "tokens=7 delims=:" %%i in ('echo %LAMBDA_ARN%') do set LAMBDA_FUNCTION=%%i

echo.
echo Updating Lambda function code...

aws lambda update-function-code ^
    --function-name %LAMBDA_FUNCTION% ^
    --s3-bucket %BUCKET_NAME% ^
    --s3-key "adr-test-api-code.zip" ^
    --region %REGION% >nul

if errorlevel 1 (
    echo ERROR: Failed to update Lambda function
    exit /b 1
)

echo.
echo ==================================================
echo Deployment Complete!
echo ==================================================
echo.
echo API Endpoint: %API_ENDPOINT%
echo.
echo Test endpoints:
echo   GET  %API_ENDPOINT%/
echo   GET  %API_ENDPOINT%/health
echo   POST %API_ENDPOINT%/token
echo   GET  %API_ENDPOINT%/history
echo   GET  %API_ENDPOINT%/quotes
echo   GET  %API_ENDPOINT%/master
echo.
echo Example curl commands:
echo.
echo 1. Health check:
echo    curl %API_ENDPOINT%/health
echo.
echo 2. Get quotes:
echo    curl "%API_ENDPOINT%/quotes?symbols=NSE:INFY-EQ,NSE:TCS-EQ,NSE:WIPRO-EQ"
echo.
echo Current scenario: %MOCK_SCENARIO%
echo.
echo To change scenario, set MOCK_SCENARIO and re-run:
echo    set MOCK_SCENARIO=high_volatility
echo    deploy.bat
echo.

REM Cleanup
rmdir /s /q "%TEMP_DIR%" 2>nul

endlocal
