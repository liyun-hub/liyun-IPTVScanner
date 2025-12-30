#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口类
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import sys
import os
import subprocess

# 设置进程启动信息，用于隐藏控制台窗口
startupinfo = None
if sys.platform.startswith('win32'):
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE

from gui.config_panel import ConfigPanel
from gui.channel_list import ChannelList
from core.scanner import Scanner


class MainWindow:
    """主窗口类"""
    
    def __init__(self, root, config):
        """初始化主窗口"""
        self.root = root
        self.config = config
        self.scanner = None
        self.scan_thread = None
        
        # 设置窗口标题和大小
        self.root.title("栗云IPTV搜索工具 V1.0")
        self.root.geometry("1280x720")
        self.root.minsize(1280, 720)
        
        # 添加调试信息，检查ffmpeg和ffprobe是否可用
        print("=== 调试信息：检查内置ffmpeg和ffprobe ===")
        from core.channel_parser import is_ffprobe_available
        print(f"ffprobe是否可用: {is_ffprobe_available()}")
        
        # 检查ffmpeg是否可用
        import os
        import subprocess
        # 使用正斜杠路径，确保跨平台兼容性
        ffmpeg_path = "d:/ximu-OneDrive/OneDrive - 默认目录/桌面/liyuniptvscan/resources/ffmpeg/ffmpeg-8.0.1/bin/ffmpeg.exe"
        print(f"ffmpeg路径: {ffmpeg_path}")
        print(f"ffmpeg文件是否存在: {os.path.exists(ffmpeg_path)}")
        
        try:
            result = subprocess.run(
                [ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                timeout=2,
                startupinfo=startupinfo
            )
            print(f"ffmpeg返回码: {result.returncode}")
            print(f"ffmpeg可用: {result.returncode == 0}")
        except Exception as e:
            print(f"检查ffmpeg时发生错误: {e}")
        
        print("=== 调试信息结束 ===")
        
        # 设置全局样式
        self.setup_style()
        
        # 创建主布局
        self.create_main_layout()
        
        # 初始化组件
        self.init_components()
        
        # 绑定事件
        self.bind_events()
    
    def setup_style(self):
        """设置全局样式"""
        style = ttk.Style()
        style.theme_use("clam")
        
        # 设置表头样式
        style.configure("Treeview.Heading", font=("Microsoft YaHei", 10, "bold"))
        # 设置表格内容样式
        style.configure("Treeview", font=("Microsoft YaHei", 9), rowheight=25)
        # 设置按钮样式
        style.configure("TButton", font=("Microsoft YaHei", 10))
        # 设置标签样式
        style.configure("TLabel", font=("Microsoft YaHei", 10))
        # 设置输入框样式
        style.configure("TEntry", font=("Microsoft YaHei", 10))
    
    def create_main_layout(self):
        """创建主布局"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 顶部配置区域
        self.config_frame = ttk.LabelFrame(main_frame, text="配置", padding="10")
        self.config_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 中间频道列表区域
        self.channel_frame = ttk.LabelFrame(main_frame, text="频道列表", padding="10")
        self.channel_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 底部控制区域
        self.control_frame = ttk.Frame(main_frame)
        self.control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 进度显示区域
        self.status_frame = ttk.Frame(main_frame)
        self.status_frame.pack(fill=tk.X)
    
    def init_components(self):
        """初始化组件"""
        # 配置面板
        self.config_panel = ConfigPanel(self.config_frame, self.config)
        
        # 频道列表
        self.channel_list = ChannelList(self.channel_frame, self.config)
        
        # 控制按钮
        self.create_control_buttons()
        
        # 进度显示
        self.create_status_bar()
    
    def create_control_buttons(self):
        """创建控制按钮"""
        # 开始扫描按钮
        self.start_btn = ttk.Button(self.control_frame, text="开始扫描", command=self.start_scan)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        # 暂停扫描按钮
        self.pause_btn = ttk.Button(self.control_frame, text="暂停扫描", command=self.pause_scan, state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=5)
        
        # 继续扫描按钮
        self.resume_btn = ttk.Button(self.control_frame, text="继续扫描", command=self.resume_scan, state=tk.DISABLED)
        self.resume_btn.pack(side=tk.LEFT, padx=5)
        
        # 取消扫描按钮
        self.cancel_btn = ttk.Button(self.control_frame, text="取消扫描", command=self.cancel_scan, state=tk.DISABLED)
        self.cancel_btn.pack(side=tk.LEFT, padx=5)
        
        # 保存结果按钮
        self.save_btn = ttk.Button(self.control_frame, text="保存结果", command=self.save_results)
        self.save_btn.pack(side=tk.LEFT, padx=5)
        
        # 加载结果按钮
        self.load_btn = ttk.Button(self.control_frame, text="加载结果", command=self.load_results)
        self.load_btn.pack(side=tk.LEFT, padx=5)
        
        # 导出按钮
        self.export_btn = ttk.Button(self.control_frame, text="导出频道", command=self.export_channels)
        self.export_btn.pack(side=tk.LEFT, padx=5)
        
        # 清空按钮
        self.clear_btn = ttk.Button(self.control_frame, text="清空列表", command=self.clear_channels)
        self.clear_btn.pack(side=tk.LEFT, padx=5)
        
        # 关于按钮
        self.about_btn = ttk.Button(self.control_frame, text="关于", command=self.show_about)
        self.about_btn.pack(side=tk.RIGHT, padx=5)
    
    def create_status_bar(self):
        """创建状态栏"""
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.status_frame, variable=self.progress_var, mode="determinate")
        self.progress_bar.pack(fill=tk.X, side=tk.LEFT, expand=True, padx=5)
        
        # 状态标签
        self.status_var = tk.StringVar(value="就绪")
        self.status_label = ttk.Label(self.status_frame, textvariable=self.status_var, width=30)
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        # 频道计数
        self.channel_count_var = tk.StringVar(value="发现频道: 0")
        self.channel_count_label = ttk.Label(self.status_frame, textvariable=self.channel_count_var, width=20)
        self.channel_count_label.pack(side=tk.LEFT, padx=5)
        
        # 版本信息和开源声明
        version_info = ttk.Label(self.status_frame, text="V1.0 | MIT开源协议 | GitHub: https://github.com/liyun-hub/liyun-IPTVScanner", relief=tk.SUNKEN)
        version_info.pack(side=tk.RIGHT, padx=5)
    
    def bind_events(self):
        """绑定事件"""
        pass
    
    def start_scan(self):
        """开始扫描"""
        # 获取配置
        config = self.config_panel.get_config()
        
        # 验证配置
        if not self.validate_config(config):
            return
        
        # 更新按钮状态
        self.start_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.NORMAL)
        self.cancel_btn.config(state=tk.NORMAL)
        self.resume_btn.config(state=tk.DISABLED)
        
        # 清空频道列表
        self.channel_list.clear()
        
        # 创建扫描器
        self.scanner = Scanner(config)
        
        # 绑定扫描事件
        self.scanner.on_channel_found = self.on_channel_found
        self.scanner.on_scan_progress = self.on_scan_progress
        self.scanner.on_scan_completed = self.on_scan_completed
        self.scanner.on_scan_paused = self.on_scan_paused
        self.scanner.on_scan_resumed = self.on_scan_resumed
        
        # 启动扫描线程
        self.scan_thread = threading.Thread(target=self.scanner.start_scan, daemon=True)
        self.scan_thread.start()
        
        # 更新状态
        self.status_var.set("正在扫描...")
    
    def pause_scan(self):
        """暂停扫描"""
        if self.scanner:
            self.scanner.pause_scan()
    
    def resume_scan(self):
        """继续扫描"""
        if self.scanner:
            self.scanner.resume_scan()
    
    def cancel_scan(self):
        """取消扫描"""
        if self.scanner:
            self.scanner.cancel_scan()
    
    def stop_scan(self):
        """停止扫描"""
        if self.scanner:
            self.scanner.cancel_scan()
    
    def on_channel_found(self, channel_info):
        """发现频道回调"""
        self.channel_list.add_channel(channel_info)
        # 更新频道计数
        self.channel_count_var.set(f"发现频道: {self.channel_list.get_channel_count()}")
    
    def on_scan_progress(self, progress, total, current):
        """扫描进度回调"""
        # 更新进度条
        if total > 0:
            self.progress_var.set((progress / total) * 100)
        # 更新状态
        self.status_var.set(f"正在扫描: {current} / {total}")
        # 刷新界面
        self.root.update_idletasks()
    
    def on_scan_completed(self, channels):
        """扫描完成回调"""
        # 更新按钮状态
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED)
        self.cancel_btn.config(state=tk.DISABLED)
        self.resume_btn.config(state=tk.DISABLED)
        # 更新状态
        self.status_var.set("扫描完成")
        self.progress_var.set(100)
        # 显示结果
        messagebox.showinfo("扫描完成", f"共发现 {len(channels)} 个频道")
    
    def on_scan_paused(self):
        """扫描暂停回调"""
        self.pause_btn.config(state=tk.DISABLED)
        self.resume_btn.config(state=tk.NORMAL)
        self.status_var.set("扫描已暂停")
    
    def on_scan_resumed(self):
        """扫描继续回调"""
        self.pause_btn.config(state=tk.NORMAL)
        self.resume_btn.config(state=tk.DISABLED)
        self.status_var.set("继续扫描...")
    
    def validate_config(self, config):
        """验证配置"""
        # 验证udpxy路径
        if not config.get("udpxy_path"):
            messagebox.showerror("错误", "请输入udpxy路径")
            return False
        
        # 验证端口范围
        port_start = config.get("port_start")
        port_end = config.get("port_end")
        if port_start > port_end:
            messagebox.showerror("错误", "端口起始值必须小于或等于结束值")
            return False
        
        # 验证超时时间
        if config.get("timeout") <= 0:
            messagebox.showerror("错误", "超时时间必须大于0")
            return False
        
        # 验证并发数量
        if config.get("max_workers") <= 0:
            messagebox.showerror("错误", "并发数量必须大于0")
            return False
        
        return True
    
    def save_results(self):
        """保存结果"""
        self.channel_list.save_channels()
    
    def load_results(self):
        """加载结果"""
        self.channel_list.load_channels()
        # 更新频道计数
        self.channel_count_var.set(f"发现频道: {self.channel_list.get_channel_count()}")
    
    def export_channels(self):
        """导出频道"""
        self.channel_list.export_channels()
    
    def clear_channels(self):
        """清空频道列表"""
        if messagebox.askokcancel("确认", "确定要清空频道列表吗？"):
            self.channel_list.clear()
            self.channel_count_var.set("发现频道: 0")
    
    def show_about(self):
        """显示关于对话框"""
        about_window = tk.Toplevel(self.root)
        about_window.title("关于栗云IPTV搜索工具")
        about_window.geometry("400x200")
        about_window.resizable(False, False)
        
        # 居中显示
        about_window.transient(self.root)
        about_window.grab_set()
        
        # 创建内容框架
        content_frame = ttk.Frame(about_window, padding="20")
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加标题
        title_label = ttk.Label(content_frame, text="栗云IPTV搜索工具", font=("Microsoft YaHei", 14, "bold"))
        title_label.pack(pady=(0, 10))
        
        # 添加版本信息
        version_label = ttk.Label(content_frame, text="版本: V1.0")
        version_label.pack(anchor=tk.W, pady=2)
        
        # 添加开源协议
        license_label = ttk.Label(content_frame, text="开源协议: MIT")
        license_label.pack(anchor=tk.W, pady=2)
        
        # 添加GitHub链接
        repo_label = ttk.Label(content_frame, text="GitHub仓库: ", foreground="blue", cursor="hand2")
        repo_label.pack(anchor=tk.W, pady=2)
        
        repo_link = ttk.Label(content_frame, text="https://github.com/liyun-hub/liyun-IPTVScanner", 
                              foreground="blue", cursor="hand2")
        repo_link.pack(anchor=tk.W, pady=2)
        
        # 添加复制链接按钮
        copy_btn = ttk.Button(content_frame, text="复制仓库链接", command=lambda: self.copy_to_clipboard("https://github.com/liyun-hub/liyun-IPTVScanner"))
        copy_btn.pack(pady=(10, 0))
        
        # 添加关闭按钮
        close_btn = ttk.Button(content_frame, text="关闭", command=about_window.destroy)
        close_btn.pack(pady=5)
        
        # 绑定链接点击事件
        def on_repo_link_click(event):
            import webbrowser
            webbrowser.open("https://github.com/liyun-hub/liyun-IPTVScanner")
        
        repo_link.bind("<Button-1>", on_repo_link_click)
        
        # 绑定鼠标悬停效果
        def on_enter(event):
            event.widget.config(foreground="purple")
        
        def on_leave(event):
            event.widget.config(foreground="blue")
        
        repo_link.bind("<Enter>", on_enter)
        repo_link.bind("<Leave>", on_leave)
    
    def copy_to_clipboard(self, text):
        """复制文本到剪贴板"""
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()  # 确保剪贴板内容被更新
        messagebox.showinfo("提示", "仓库链接已复制到剪贴板")
