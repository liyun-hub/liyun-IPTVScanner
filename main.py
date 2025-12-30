#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IPTV组播频道搜索器主程序入口
"""

import sys
import os
import tkinter as tk
from tkinter import ttk, messagebox

# 管理员权限相关功能已移至gui/main_window.py中，仅在需要时调用

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from gui.main_window import MainWindow
from utils.config import Config
from utils.logger import setup_logger


def main():
    """主函数"""
    # 初始化日志
    logger = setup_logger()
    logger.info("栗云IPTV搜索工具启动")
    
    # 初始化配置
    config = Config()
    
    # 创建主窗口
    root = tk.Tk()
    app = MainWindow(root, config)
    
    # 设置窗口关闭事件
    def on_closing():
        if messagebox.askokcancel("退出", "确定要退出吗？"):
            app.stop_scan()
            root.destroy()
            logger.info("栗云IPTV搜索工具退出")
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    # 启动主循环
    try:
        root.mainloop()
    except Exception as e:
        logger.error(f"程序异常退出: {e}")
        messagebox.showerror("错误", f"程序异常退出: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()