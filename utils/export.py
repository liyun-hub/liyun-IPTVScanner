#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
导出功能模块
"""

import os
import json


def export_channels(channels, file_path, export_format, config):
    """导出频道列表
    
    Args:
        channels (list): 频道列表
        file_path (str): 导出文件路径
        export_format (str): 导出格式 (m3u, txt, json)
        config (Config): 配置对象
    """
    # 根据格式调用不同的导出函数
    if export_format.lower() == "m3u":
        _export_m3u(channels, file_path, config)
    elif export_format.lower() == "txt":
        _export_txt(channels, file_path, config)
    elif export_format.lower() == "json":
        _export_json(channels, file_path, config)
    else:
        raise ValueError(f"不支持的导出格式: {export_format}")


def _export_m3u(channels, file_path, config):
    """导出为M3U格式
    
    Args:
        channels (list): 频道列表
        file_path (str): 导出文件路径
        config (Config): 配置对象
    """
    with open(file_path, "w", encoding="utf-8") as f:
        # M3U文件头
        f.write("#EXTM3U\n")
        
        for channel in channels:
            # 生成EXTINF行
            extinf = f"#EXTINF:-1 tvg-name=\"{channel['name']}\" tvg-id=\"{channel['ip']}:{channel['port']}\" group-title=\"IPTV\"," if channel.get('name') else "#EXTINF:-1,"
            # 生成频道名称
            channel_name = channel.get('name', f"{channel['ip']}:{channel['port']}")
            f.write(f"{extinf}{channel_name}\n")
            # 写入播放地址
            f.write(f"{channel['udpxy_url']}\n")


def _export_txt(channels, file_path, config):
    """导出为TXT格式
    
    Args:
        channels (list): 频道列表
        file_path (str): 导出文件路径
        config (Config): 配置对象
    """
    with open(file_path, "w", encoding="utf-8") as f:
        for channel in channels:
            # 生成频道名称
            channel_name = channel.get('name', f"{channel['ip']}:{channel['port']}")
            line = f"{channel_name} | {channel['udpxy_url']} | {channel.get('protocol', '')} | {channel.get('bitrate', '')}\n"
            f.write(line)


def _export_json(channels, file_path, config):
    """导出为JSON格式
    
    Args:
        channels (list): 频道列表
        file_path (str): 导出文件路径
        config (Config): 配置对象
    """
    with open(file_path, "w", encoding="utf-8") as f:
        # 如果只有一个频道，直接写入对象，否则写入数组
        if len(channels) == 1:
            json.dump(channels[0], f, indent=4, ensure_ascii=False)
        else:
            json.dump(channels, f, indent=4, ensure_ascii=False)