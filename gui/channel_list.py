#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
频道列表类
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
from pathlib import Path

from utils.export import export_channels


class ChannelList:
    """频道列表类"""
    
    def __init__(self, parent, config):
        """初始化频道列表"""
        self.parent = parent
        self.config = config
        self.channels = []
        
        # 创建列表布局
        self.create_list_layout()
        
        # 初始化右键菜单
        self.create_context_menu()
    
    def create_list_layout(self):
        """创建列表布局"""
        # 搜索框架
        search_frame = ttk.Frame(self.parent)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="搜索:").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.search_var.trace("w", self.on_search)
        
        # 列表框架
        list_frame = ttk.Frame(self.parent)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 滚动条
        self.scrollbar_y = ttk.Scrollbar(list_frame, orient=tk.VERTICAL)
        self.scrollbar_x = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL)
        
        # 频道列表
        self.tree = ttk.Treeview(
            list_frame,
            columns=("name", "ip", "port", "protocol", "video_codec", "audio_codec", "resolution", "video_fps"),
            show="headings",
            yscrollcommand=self.scrollbar_y.set,
            xscrollcommand=self.scrollbar_x.set,
            height=12  # 减小高度，适应1280x720分辨率
        )
        
        # 设置列标题和宽度
        self.tree.heading("name", text="频道名称", command=lambda: self.sort_by_column("name"))
        self.tree.heading("ip", text="IP地址", command=lambda: self.sort_by_column("ip"))
        self.tree.heading("port", text="端口", command=lambda: self.sort_by_column("port"))
        self.tree.heading("protocol", text="协议", command=lambda: self.sort_by_column("protocol"))
        self.tree.heading("video_codec", text="视频编码", command=lambda: self.sort_by_column("video_codec"))
        self.tree.heading("audio_codec", text="音频编码", command=lambda: self.sort_by_column("audio_codec"))
        self.tree.heading("resolution", text="分辨率", command=lambda: self.sort_by_column("resolution"))
        self.tree.heading("video_fps", text="帧率", command=lambda: self.sort_by_column("video_fps"))
        
        # 设置列宽
        self.tree.column("name", width=250, anchor=tk.W)  # 增加频道名称列宽
        self.tree.column("ip", width=150, anchor=tk.CENTER)
        self.tree.column("port", width=80, anchor=tk.CENTER)
        self.tree.column("protocol", width=100, anchor=tk.CENTER)
        self.tree.column("video_codec", width=100, anchor=tk.CENTER)
        self.tree.column("audio_codec", width=100, anchor=tk.CENTER)
        self.tree.column("resolution", width=120, anchor=tk.CENTER)  # 增加分辨率列宽
        self.tree.column("video_fps", width=80, anchor=tk.CENTER)
        
        # 绑定双击事件
        self.tree.bind("<Double-1>", self.on_double_click)
        # 绑定右键菜单
        self.tree.bind("<Button-3>", self.on_right_click)
        
        # 配置滚动条
        self.scrollbar_y.config(command=self.tree.yview)
        self.scrollbar_x.config(command=self.tree.xview)
        
        # 使用grid布局替代pack布局，确保滚动条正确显示
        self.tree.grid(row=0, column=0, sticky=tk.NSEW)
        self.scrollbar_y.grid(row=0, column=1, sticky=tk.NS)
        self.scrollbar_x.grid(row=1, column=0, sticky=tk.EW)
        
        # 配置grid布局，确保TreeView和滚动条正确调整大小
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        # 确保父容器也支持grid布局
        self.parent.grid_rowconfigure(0, weight=1)
        self.parent.grid_columnconfigure(0, weight=1)
    
    def create_context_menu(self):
        """创建右键菜单"""
        self.context_menu = tk.Menu(self.parent, tearoff=0)
        self.context_menu.add_command(label="播放频道", command=self.play_channel)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="删除频道", command=self.delete_channel)
    
    def add_channel(self, channel_info):
        """添加频道"""
        # 检查是否已存在相同IP和端口的频道
        for channel in self.channels:
            if channel["ip"] == channel_info["ip"] and channel["port"] == channel_info["port"]:
                return
        
        # 添加到频道列表
        self.channels.append(channel_info)
        
        # 插入到TreeView
        self.tree.insert("", tk.END, values=(
            channel_info["name"],
            channel_info["ip"],
            channel_info["port"],
            channel_info["protocol"],
            channel_info.get("video_codec", ""),
            channel_info.get("audio_codec", ""),
            channel_info.get("resolution", ""),
            channel_info.get("video_fps", "")
        ))
    
    def get_channel_count(self):
        """获取频道数量"""
        return len(self.channels)
    
    def clear(self):
        """清空频道列表"""
        # 清空TreeView
        for item in self.tree.get_children():
            self.tree.delete(item)
        # 清空频道列表
        self.channels.clear()
    
    def on_double_click(self, event):
        """双击事件"""
        selected_item = self.tree.selection()
        if selected_item:
            self.play_channel()
    
    def on_right_click(self, event):
        """右键点击事件"""
        # 获取点击位置
        x, y = event.x_root, event.y_root
        # 获取选中项
        selected_item = self.tree.identify_row(event.y)
        if selected_item:
            self.tree.selection_set(selected_item)
            self.context_menu.post(x, y)
    
    def play_channel(self):
        """播放频道"""
        selected_item = self.tree.selection()
        if selected_item:
            item = selected_item[0]
            values = self.tree.item(item, "values")
            name, ip, port = values[0], values[1], values[2]
            # 生成播放URL
            play_url = f"{self.config.get('udpxy_path')}/rtp/{ip}:{port}"
            print(f"播放频道: {name}, URL: {play_url}")
            # 这里可以添加调用外部播放器的代码
            messagebox.showinfo("播放", f"准备播放频道: {name}\nURL: {play_url}")
    
    def delete_channel(self):
        """删除频道"""
        selected_item = self.tree.selection()
        if selected_item:
            if messagebox.askokcancel("确认", "确定要删除选中的频道吗？"):
                item = selected_item[0]
                values = self.tree.item(item, "values")
                ip, port = values[1], values[2]
                
                # 从TreeView删除
                self.tree.delete(item)
                
                # 从频道列表删除
                self.channels = [c for c in self.channels if not (c["ip"] == ip and c["port"] == port)]
    
    def on_search(self, *args):
        """搜索事件"""
        search_text = self.search_var.get().lower()
        
        # 清空TreeView
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 重新添加匹配的频道
        for channel in self.channels:
            if search_text in channel["name"].lower() or \
               search_text in channel["ip"] or \
               search_text in str(channel["port"]) or \
               search_text in channel["protocol"].lower():
                self.tree.insert("", tk.END, values=(
                    channel["name"],
                    channel["ip"],
                    channel["port"],
                    channel["protocol"],
                    channel.get("video_codec", ""),
                    channel.get("audio_codec", ""),
                    channel.get("resolution", ""),
                    channel.get("video_fps", "")
                ))
    
    def sort_by_column(self, column):
        """按列排序"""
        # 获取当前排序状态
        current_sort = self.tree.heading(column, "text")
        
        # 定义排序函数
        def sort_func(channel):
            value = channel.get(column, "")
            if column == "port":
                return int(value)
            else:
                return str(value).lower()
        
        # 排序频道列表
        self.channels.sort(key=sort_func)
        
        # 清空TreeView并重新添加
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        for channel in self.channels:
            self.tree.insert("", tk.END, values=(
                channel["name"],
                channel["ip"],
                channel["port"],
                channel["protocol"],
                channel.get("video_codec", ""),
                channel.get("audio_codec", ""),
                channel.get("resolution", ""),
                channel.get("video_fps", "")
            ))
    
    def save_channels(self):
        """保存频道列表"""
        try:
            # 确保数据目录存在
            data_dir = Path("data")
            data_dir.mkdir(exist_ok=True)
            
            # 保存频道列表
            with open(data_dir / "channels.json", "w", encoding="utf-8") as f:
                json.dump(self.channels, f, indent=4, ensure_ascii=False)
            
            messagebox.showinfo("保存成功", "频道列表已保存")
            return True
        except Exception as e:
            messagebox.showerror("保存失败", f"保存频道列表失败: {e}")
            return False
    
    def load_channels(self):
        """加载频道列表"""
        try:
            data_file = Path("data") / "channels.json"
            if data_file.exists():
                with open(data_file, "r", encoding="utf-8") as f:
                    channels = json.load(f)
                
                # 清空当前列表
                self.clear()
                
                # 添加加载的频道
                for channel in channels:
                    self.add_channel(channel)
                
                messagebox.showinfo("加载成功", f"已加载 {len(channels)} 个频道")
                return True
            else:
                messagebox.showinfo("提示", "没有找到保存的频道列表")
                return False
        except Exception as e:
            messagebox.showerror("加载失败", f"加载频道列表失败: {e}")
            return False
    
    def export_channels(self):
        """导出频道"""
        if not self.channels:
            messagebox.showinfo("提示", "没有频道可以导出")
            return
        
        # 选择导出格式
        format_choices = ["M3U格式", "TXT格式", "JSON格式"]
        format_var = tk.StringVar(value=format_choices[0])
        
        dialog = tk.Toplevel(self.parent)
        dialog.title("导出频道")
        dialog.geometry("400x200")
        dialog.resizable(False, False)
        
        # 格式选择
        format_frame = ttk.Frame(dialog, padding="10")
        format_frame.pack(fill=tk.X)
        
        ttk.Label(format_frame, text="选择导出格式:").pack(side=tk.LEFT, padx=5)
        for choice in format_choices:
            ttk.Radiobutton(format_frame, text=choice, variable=format_var, value=choice).pack(side=tk.LEFT, padx=5)
        
        # 按钮
        button_frame = ttk.Frame(dialog, padding="10")
        button_frame.pack(fill=tk.X)
        
        def do_export():
            # 获取选中的格式
            selected_format = format_var.get()
            if selected_format == "M3U格式":
                file_format = "m3u"
                file_ext = "*.m3u"
            elif selected_format == "TXT格式":
                file_format = "txt"
                file_ext = "*.txt"
            else:
                file_format = "json"
                file_ext = "*.json"
            
            # 选择文件路径
            file_path = filedialog.asksaveasfilename(
                defaultextension=file_ext,
                filetypes=[(selected_format, file_ext), ("All Files", "*.*")],
                title="导出频道"
            )
            
            if file_path:
                # 导出所有频道
                export_channels_list = self.channels
                
                if not export_channels_list:
                    messagebox.showinfo("提示", "没有频道可以导出")
                    return
                
                # 执行导出
                try:
                    export_channels(export_channels_list, file_path, file_format, self.config)
                    messagebox.showinfo("导出成功", f"已导出 {len(export_channels_list)} 个频道")
                    dialog.destroy()
                except Exception as e:
                    messagebox.showerror("导出失败", f"导出频道失败: {e}")
        
        ttk.Button(button_frame, text="确定", command=do_export).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
    
    def load_favorites(self):
        """加载收藏频道"""
        try:
            favorites_file = Path("data") / "favorites.json"
            if favorites_file.exists():
                with open(favorites_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            return []
        except Exception as e:
            print(f"加载收藏频道失败: {e}")
            return []
    
    def save_favorites(self):
        """保存收藏频道"""
        try:
            data_dir = Path("data")
            data_dir.mkdir(exist_ok=True)
            
            with open(data_dir / "favorites.json", "w", encoding="utf-8") as f:
                json.dump(self.favorites, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存收藏频道失败: {e}")
            return False