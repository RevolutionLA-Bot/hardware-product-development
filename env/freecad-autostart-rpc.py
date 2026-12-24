# FreeCAD 启动时自动拉起 MCP RPC Server
#
# 用法（把路径换成实际安装位置）：
#   FreeCAD.exe <仓库根>/env/freecad-autostart-rpc.py
#
# 为什么需要它：
#   FreeCADMCP 插件的 RPC Server 默认要人在 GUI 里点「MCP Addon 工作台 → Start RPC Server」。
#   本机实测 computer-use 无法把 FreeCAD 窗口置为前台（activate_window 与鼠标/键盘注入均失败），
#   所以改成启动时由脚本自动拉起，端口默认 127.0.0.1:9875。
#
# 依赖：%APPDATA%\FreeCAD\v1-1\Mod\FreeCADMCP 已安装
#      （由 _aihw/setup/install_freecad_addon.ps1 复制进去）

import os
import sys

import FreeCAD
from PySide import QtCore

addon = os.path.join(os.environ.get("APPDATA", ""), "FreeCAD", "v1-1", "Mod", "FreeCADMCP")
if addon not in sys.path:
    sys.path.insert(0, addon)


def _start():
    try:
        from rpc_server import rpc_server

        msg = rpc_server.start_rpc_server()
        FreeCAD.Console.PrintMessage("MCP_AUTOSTART: " + str(msg) + "\n")
    except Exception as exc:
        FreeCAD.Console.PrintError(
            "MCP_AUTOSTART_FAILED: %s: %s\n" % (type(exc).__name__, exc)
        )


# 等界面就绪后再启动，否则 GUI 派发线程还没准备好
QtCore.QTimer.singleShot(4000, _start)
FreeCAD.Console.PrintMessage("MCP_AUTOSTART: scheduled\n")
