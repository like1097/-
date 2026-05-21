@echo off
chcp 65001 > nul

REM ==========================================================
REM   Claude Code  C: -> D:  Migration Script
REM   Migrates ~520M of Claude data + binary to D:\Claude\
REM   Creates junctions so paths still resolve transparently.
REM ==========================================================

REM ---- 自动请求管理员权限（双击友好） ----
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo 正在请求管理员权限...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

REM ---- 切换到脚本所在目录，避免双击时 CWD 在 system32 ----
cd /d "%~dp0"

setlocal EnableDelayedExpansion

echo.
echo ============================================================
echo   Claude Code  C盘 → D盘  迁移脚本
echo ============================================================
echo.
echo   将迁移以下内容到 D:\Claude\
echo     - .claude\projects     (~69M, 会话历史+记忆)
echo     - .claude\plugins      (~7M)
echo     - .claude\skills       (~3M)
echo     - .claude\agents       (~3M)
echo     - .claude\file-history (~3M)
echo     - .claude\backups      (~150K)
echo     - @anthropic-ai\       (~437M, Claude Code 本体)
echo.
echo   总计约 520MB
echo.
echo   ⚠️  请确保所有 Claude Code 窗口已完全关闭！
echo   ⚠️  包括所有终端里运行的 claude 命令、IDE 中的扩展等
echo.
pause

REM ---- 检查是否还有 claude 进程在跑 ----
tasklist /FI "IMAGENAME eq node.exe" 2>nul | find /I "node.exe" >nul
if not errorlevel 1 (
    echo.
    echo ⚠️  检测到 node.exe 在运行，Claude Code 可能未关闭。
    echo    建议先在任务管理器中确认，然后按任意键继续，或 Ctrl+C 取消。
    pause
)

set "SRC_CLAUDE=C:\Users\Elevoc\.claude"
set "DST_CLAUDE=D:\Claude\.claude"
set "SRC_CC=C:\Users\Elevoc\AppData\Roaming\npm\node_modules\@anthropic-ai"
set "DST_CC=D:\Claude\npm-anthropic-ai"

REM ---- 0. 检查 D 盘是否存在 ----
if not exist "D:\" (
    echo.
    echo ❌ 未检测到 D 盘！请确认 D 盘存在且可写。
    echo.
    pause
    exit /b 1
)

REM ---- 1. 准备目标目录 ----
echo.
echo [1/4] 准备 D 盘目标目录...
if not exist "D:\Claude" mkdir "D:\Claude"
if not exist "%DST_CLAUDE%" mkdir "%DST_CLAUDE%"

REM ---- 2. 备份关键配置 ----
echo [2/4] 备份关键配置文件...
if not exist "D:\Claude\_backup_before_migration" mkdir "D:\Claude\_backup_before_migration"
copy /Y "C:\Users\Elevoc\.claude.json" "D:\Claude\_backup_before_migration\" >nul 2>&1
copy /Y "%SRC_CLAUDE%\settings.json" "D:\Claude\_backup_before_migration\" >nul 2>&1
copy /Y "%SRC_CLAUDE%\settings.local.json" "D:\Claude\_backup_before_migration\" >nul 2>&1
echo     已备份到 D:\Claude\_backup_before_migration\

REM ---- 3. 迁移数据 ----
echo.
echo [3/4] 开始迁移文件 (使用 robocopy /MOVE)...
echo.

for %%D in (projects plugins skills agents file-history backups) do (
    if exist "%SRC_CLAUDE%\%%D" (
        echo   ▶ 迁移 .claude\%%D ...
        robocopy "%SRC_CLAUDE%\%%D" "%DST_CLAUDE%\%%D" /E /MOVE /NFL /NDL /NJH /NJS /NC /NS >nul
        if errorlevel 8 (
            echo     ❌ 失败！请检查 %%D 目录是否被占用。
            goto :error
        ) else (
            echo     ✅ 完成
        )
    ) else (
        echo   ⏭️  跳过 %%D ^(不存在^)
    )
)

REM ---- 迁移 Claude Code 本体 ----
if exist "%SRC_CC%" (
    echo   ▶ 迁移 Claude Code 本体 @anthropic-ai ^(437M, 较慢^)...
    robocopy "%SRC_CC%" "%DST_CC%" /E /MOVE /NFL /NDL /NJH /NJS /NC /NS >nul
    if errorlevel 8 (
        echo     ❌ 失败！Claude Code 可能未完全关闭。
        goto :error
    ) else (
        echo     ✅ 完成
    )
) else (
    echo   ⏭️  跳过 @anthropic-ai ^(已不在原位^)
)

REM ---- 4. 创建 junction ----
echo.
echo [4/4] 创建 junction 链接...
echo.

for %%D in (projects plugins skills agents file-history backups) do (
    if exist "%DST_CLAUDE%\%%D" (
        if not exist "%SRC_CLAUDE%\%%D" (
            mklink /J "%SRC_CLAUDE%\%%D" "%DST_CLAUDE%\%%D" >nul
            if errorlevel 1 (
                echo   ❌ junction 创建失败: %%D
            ) else (
                echo   ✅ %SRC_CLAUDE%\%%D  ->  %DST_CLAUDE%\%%D
            )
        )
    )
)

if exist "%DST_CC%" (
    if not exist "%SRC_CC%" (
        mklink /J "%SRC_CC%" "%DST_CC%" >nul
        if errorlevel 1 (
            echo   ❌ junction 创建失败: @anthropic-ai
        ) else (
            echo   ✅ %SRC_CC%  ->  %DST_CC%
        )
    )
)

echo.
echo ============================================================
echo   ✅ 迁移完成！
echo ============================================================
echo.
echo   现在可以正常启动 Claude Code 了。
echo   原 C 盘路径已通过 junction 透明指向 D 盘，无需改任何配置。
echo.
echo   验证：在新终端运行  claude --version
echo.
echo   如需回滚：
echo     1. 删除 C 盘的 junction（用 rmdir，不要用 del）
echo     2. 把 D:\Claude\ 下的对应目录搬回 C 盘原位置
echo.
pause
goto :eof

:error
echo.
echo ============================================================
echo   ❌ 迁移中断
echo ============================================================
echo   请检查上方错误，关闭所有 Claude 进程后重新运行此脚本。
echo   已迁移到 D 盘的部分可以手动搬回 C 盘，或重新运行脚本继续。
echo.
pause
exit /b 1
