#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置面板类
"""

import tkinter as tk
from tkinter import ttk


# Tooltip实现
class Tooltip:
    """简单的tooltip实现"""
    
    def __init__(self, widget, text):
        """初始化tooltip"""
        self.widget = widget
        self.text = text
        self.tooltip = None
        self.widget.bind("<Enter>", self.show_tooltip)
        self.widget.bind("<Leave>", self.hide_tooltip)
    
    def show_tooltip(self, event):
        """显示tooltip"""
        # 创建tooltip窗口
        self.tooltip = tk.Toplevel(self.widget)
        self.tooltip.wm_overrideredirect(True)
        
        # 计算tooltip位置
        x = event.x_root + 10
        y = event.y_root + 10
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        # 创建label
        label = ttk.Label(self.tooltip, text=self.text, background="#ffffe0", relief="solid", borderwidth=1, padding=5)
        label.pack()
    
    def hide_tooltip(self, event):
        """隐藏tooltip"""
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None


class ConfigPanel:
    """配置面板类"""
    
    def __init__(self, parent, config):
        """初始化配置面板"""
        self.parent = parent
        self.config = config
        
        # 创建配置项
        self.create_config_items()
    
    def create_config_items(self):
        """创建配置项"""
        # 第一行：udpxy路径
        udpxy_frame = ttk.Frame(self.parent)
        udpxy_frame.pack(fill=tk.X, pady=(0, 10))
        
        udpxy_label = ttk.Label(udpxy_frame, text="udpxy路径:", width=10)
        udpxy_label.pack(side=tk.LEFT, padx=5)
        Tooltip(udpxy_label, "例如: http://10.3.0.1:369")
        
        self.udpxy_entry = ttk.Entry(udpxy_frame)
        self.udpxy_entry.pack(fill=tk.X, expand=True, padx=5)
        self.udpxy_entry.insert(0, "")  # 默认空值
        Tooltip(self.udpxy_entry, "请输入udpxy服务器地址，格式为http://ip:port")
        
        # 第二行：端口设置和超时时间
        port_timeout_frame = ttk.Frame(self.parent)
        port_timeout_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 端口扫描类型选择
        port_scan_label = ttk.Label(port_timeout_frame, text="端口扫描:", width=10)
        port_scan_label.pack(side=tk.LEFT, padx=5)
        Tooltip(port_scan_label, "选择扫描方式")
        
        self.port_scan_type = tk.StringVar(value="single")  # 默认单端口扫描
        
        # 创建单选按钮组
        range_radio = ttk.Radiobutton(port_timeout_frame, text="范围扫描", variable=self.port_scan_type, value="range", command=self._toggle_port_inputs)
        range_radio.pack(side=tk.LEFT, padx=5)
        Tooltip(range_radio, "扫描指定端口范围")
        
        single_radio = ttk.Radiobutton(port_timeout_frame, text="单端口扫描", variable=self.port_scan_type, value="single", command=self._toggle_port_inputs)
        single_radio.pack(side=tk.LEFT, padx=5)
        Tooltip(single_radio, "只扫描单个端口")
        
        # 端口范围输入框
        self.port_range_frame = ttk.Frame(port_timeout_frame)
        
        port_start_frame = ttk.Frame(self.port_range_frame)
        port_start_frame.pack(side=tk.LEFT, padx=5)
        port_start_label = ttk.Label(port_start_frame, text="起始:")
        port_start_label.pack(side=tk.LEFT)
        Tooltip(port_start_label, "输入起始端口号")
        
        self.port_start_entry = ttk.Entry(port_start_frame, width=10)
        self.port_start_entry.pack(side=tk.LEFT, padx=5)
        self.port_start_entry.insert(0, "")  # 默认空值
        Tooltip(self.port_start_entry, "输入起始端口号")
        
        port_end_frame = ttk.Frame(self.port_range_frame)
        port_end_frame.pack(side=tk.LEFT, padx=5)
        port_end_label = ttk.Label(port_end_frame, text="结束:")
        port_end_label.pack(side=tk.LEFT)
        Tooltip(port_end_label, "输入结束端口号")
        
        self.port_end_entry = ttk.Entry(port_end_frame, width=10)
        self.port_end_entry.pack(side=tk.LEFT, padx=5)
        self.port_end_entry.insert(0, "")  # 默认空值
        Tooltip(self.port_end_entry, "输入结束端口号")
        
        # 单端口输入框
        self.single_port_frame = ttk.Frame(port_timeout_frame)
        
        single_port_label = ttk.Label(self.single_port_frame, text="端口:")
        single_port_label.pack(side=tk.LEFT)
        Tooltip(single_port_label, "输入要扫描的单个端口号")
        
        self.single_port_entry = ttk.Entry(self.single_port_frame, width=10)
        self.single_port_entry.pack(side=tk.LEFT, padx=5)
        self.single_port_entry.insert(0, "")  # 默认空值
        Tooltip(self.single_port_entry, "输入要扫描的单个端口号")
        
        # 初始显示单端口输入框
        self.single_port_frame.pack(side=tk.LEFT, padx=5)
        self.port_range_frame.pack_forget()
        
        # 超时时间
        timeout_frame = ttk.Frame(port_timeout_frame)
        timeout_frame.pack(side=tk.LEFT, padx=5)
        timeout_label = ttk.Label(timeout_frame, text="超时时间(秒):")
        timeout_label.pack(side=tk.LEFT)
        Tooltip(timeout_label, "设置扫描超时时间，单位秒")
        
        self.timeout_entry = ttk.Entry(timeout_frame, width=10)
        self.timeout_entry.pack(side=tk.LEFT, padx=5)
        self.timeout_entry.insert(0, str(self.config.get("timeout", 5)))
        Tooltip(self.timeout_entry, "设置扫描超时时间，单位秒")
        
        # 第三行：并发数量和组播范围
        worker_multicast_frame = ttk.Frame(self.parent)
        worker_multicast_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 并发数量
        workers_frame = ttk.Frame(worker_multicast_frame)
        workers_frame.pack(side=tk.LEFT, padx=5)
        workers_label = ttk.Label(workers_frame, text="并发数量:")
        workers_label.pack(side=tk.LEFT)
        Tooltip(workers_label, "1-5之间的整数，并发扫描的线程数")
        
        self.workers_entry = ttk.Entry(workers_frame, width=10)
        self.workers_entry.pack(side=tk.LEFT, padx=5)
        self.workers_entry.insert(0, "2")  # 默认值2，在1-5之间
        Tooltip(self.workers_entry, "请输入1-5之间的整数")
        
        # 组播地址范围
        multicast_label = ttk.Label(worker_multicast_frame, text="组播范围:")
        multicast_label.pack(side=tk.LEFT, padx=5)
        Tooltip(multicast_label, "支持单个IP、CIDR格式或范围格式")
        
        self.multicast_entry = ttk.Entry(worker_multicast_frame, width=30)
        self.multicast_entry.pack(side=tk.LEFT, padx=5)
        self.multicast_entry.insert(0, "")  # 默认空值
        Tooltip(self.multicast_entry, "例如: 238.0.0.1 或 238.0.0.0/8 或 235.255.2.0-235.255.3.255")
    
    def _toggle_port_inputs(self):
        """切换端口输入框显示"""
        if self.port_scan_type.get() == "range":
            # 显示范围输入框，隐藏单端口输入框
            self.port_range_frame.pack(side=tk.LEFT, padx=5)
            self.single_port_frame.pack_forget()
        else:
            # 显示单端口输入框，隐藏范围输入框
            self.single_port_frame.pack(side=tk.LEFT, padx=5)
            self.port_range_frame.pack_forget()
    
    def get_config(self):
        """获取配置"""
        # 根据扫描类型获取端口设置
        if self.port_scan_type.get() == "range":
            port_start = int(self.port_start_entry.get().strip())
            port_end = int(self.port_end_entry.get().strip())
        else:
            # 单端口扫描，起始和结束端口相同
            port = int(self.single_port_entry.get().strip())
            port_start = port
            port_end = port
        
        # 获取并发数量并确保在1-5之间
        max_workers = int(self.workers_entry.get().strip())
        # 限制并发数量在1-5之间
        max_workers = max(1, min(5, max_workers))
        
        return {
            "udpxy_path": self.udpxy_entry.get().strip(),
            "port_start": port_start,
            "port_end": port_end,
            "timeout": int(self.timeout_entry.get().strip()),
            "max_workers": max_workers,
            "multicast_range": self.multicast_entry.get().strip()
        }
    
    def save_config(self):
        """保存配置到配置文件"""
        config = self.get_config()
        # 更新配置
        self.config.set("udpxy_path", config["udpxy_path"])
        self.config.set("port_range", [config["port_start"], config["port_end"]])
        self.config.set("timeout", config["timeout"])
        self.config.set("max_workers", config["max_workers"])
        self.config.set("multicast_range", config["multicast_range"])
        return True