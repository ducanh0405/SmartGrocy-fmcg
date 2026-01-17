@echo off
echo ========================================================
echo 🚀 DATASTORM PROTOBUF COMPILER (BEAST MODE)
echo ========================================================

REM 1. Create Output Directories
if not exist "src\core\proto" mkdir "src\core\proto"
if not exist "dashboard\src\proto" mkdir "dashboard\src\proto"

REM 2. Compile for Python Core (using grpcio-tools)
echo 🐍 Compiling for Python Engine...
python -m grpc_tools.protoc -I./schemas --python_out=./src/core/proto --pyi_out=./src/core/proto ./schemas/dashboard.proto

if %ERRORLEVEL% NEQ 0 (
    echo ❌ Python Compilation Failed! Ensure 'grpcio-tools' is installed.
    echo    pip install grpcio-tools
    exit /b 1
)

REM 3. Compile for Dashboard (using protobufjs)
echo ⚛️ Compiling for Next.js Dashboard...
REM 3. Compile for Dashboard (using protobufjs)
echo ⚛️ Compiling for Next.js Dashboard...
cd dashboard
call .\node_modules\.bin\pbjs -t static-module -w commonjs -o src/proto/dashboard.js ../schemas/dashboard.proto
call .\node_modules\.bin\pbts -o src/proto/dashboard.d.ts src/proto/dashboard.js
cd ..

if %ERRORLEVEL% NEQ 0 (
    echo ❌ JS Compilation Failed! Ensure 'protobufjs-cli' is installed.
    echo    npm install protobufjs-cli --save-dev
    exit /b 1
)

echo ✅ PROTOBUF VALIDATION COMPLETE. CONTRACT SECURED.
pause
