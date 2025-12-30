#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
频道信息解析模块
"""

import subprocess
import re
import json
import os
import sys

# 设置进程启动信息，用于隐藏控制台窗口
startupinfo = None
if sys.platform.startswith('win32'):
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE


def parse_channel_info(udpxy_url, timeout=5):
    """解析频道信息
    
    Args:
        udpxy_url (str): udpxy URL
        timeout (int): 超时时间（秒）
        
    Returns:
        dict or None: 频道信息，如果解析失败则返回None
    """
    try:
        # 检查ffprobe是否可用
        if not is_ffprobe_available():
            # 如果ffprobe不可用，直接返回None，让调用方使用HTTP方法检测
            return None
        
        # 使用内置ffprobe获取流信息，添加-show_programs参数获取节目信息
        # 直接使用绝对路径
        ffprobe_path = "d:/ximu-OneDrive/OneDrive - 默认目录/桌面/liyuniptvscan/resources/ffmpeg/ffmpeg-8.0.1/bin/ffprobe.exe"
        
        cmd = [
            ffprobe_path,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            "-show_programs",  # 添加这个参数获取节目信息
            "-show_chapters",  # 添加这个参数获取章节信息
            "-timeout", str(timeout * 1000000),  # ffmpeg超时时间单位是微秒
            udpxy_url
        ]
        
        # 执行命令，先捕获字节输出，再手动处理编码
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=False,
            timeout=timeout,
            startupinfo=startupinfo
        )
        
        if result.returncode != 0:
            return None
        
        # 解析JSON输出，处理编码问题
        try:
            # 先尝试UTF-8编码
            stdout_str = result.stdout.decode('utf-8')
        except UnicodeDecodeError:
            try:
                # 再尝试GBK编码（中文Windows系统常用）
                stdout_str = result.stdout.decode('gbk')
            except UnicodeDecodeError:
                # 最后尝试Latin-1编码（兜底方案）
                stdout_str = result.stdout.decode('latin-1')
        
        info = json.loads(stdout_str)
        
        # 提取频道信息
        channel_info = {
            "name": extract_channel_name(info),
            "protocol": extract_protocol(info),
            "video_codec": extract_video_codec(info),
            "audio_codec": extract_audio_codec(info),
            "resolution": extract_resolution(info),
            "video_fps": extract_video_fps(info)
        }
        
        return channel_info
        
    except subprocess.TimeoutExpired:
        return None
    except json.JSONDecodeError:
        return None
    except FileNotFoundError:
        return None
    except Exception:
        return None


def is_ffprobe_available():
    """检查ffprobe是否可用
    
    Returns:
        bool: 如果ffprobe可用返回True，否则返回False
    """
    try:
        # 直接使用绝对路径
        ffprobe_path = "d:/ximu-OneDrive/OneDrive - 默认目录/桌面/liyuniptvscan/resources/ffmpeg/ffmpeg-8.0.1/bin/ffprobe.exe"
        
        result = subprocess.run(
            [ffprobe_path, "-version"],
            capture_output=True,
            text=True,
            timeout=2,
            startupinfo=startupinfo
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False
    except Exception:
        return False


def extract_channel_name(info):
    """提取频道名称
    
    Args:
        info (dict): ffprobe输出的JSON信息
        
    Returns:
        str: 频道名称
    """
    # 从programs中提取名称（这是MPEG-TS流中频道名称的标准位置）
    if "programs" in info:
        for program in info["programs"]:
            if "tags" in program:
                if "service_name" in program["tags"]:
                    service_name = program["tags"]["service_name"]
                    if service_name:
                        # 确保返回的是字符串类型
                        return str(service_name)
                elif "title" in program["tags"]:
                    return str(program["tags"]["title"])
    
    # 从format标签中提取名称
    if "format" in info and "tags" in info["format"]:
        tags = info["format"]["tags"]
        if "title" in tags:
            return str(tags["title"])
        elif "filename" in tags:
            return str(tags["filename"])
    
    # 从流标签中提取名称
    for stream in info.get("streams", []):
        if "tags" in stream:
            if "title" in stream["tags"]:
                return str(stream["tags"]["title"])
            elif "filename" in stream["tags"]:
                return str(stream["tags"]["filename"])
    
    return "未知频道"


def extract_protocol(info):
    """提取协议类型
    
    Args:
        info (dict): ffprobe输出的JSON信息
        
    Returns:
        str: 协议类型
    """
    if "format" in info and "format_name" in info["format"]:
        return info["format"]["format_name"].split(",")[0]
    return "unknown"


def extract_bitrate(info):
    """提取码率
    
    Args:
        info (dict): ffprobe输出的JSON信息
        
    Returns:
        str: 码率
    """
    video_bitrate = 0
    total_bitrate = 0
    
    # 1. 首先尝试从format中获取总码率（有些流可能会提供）
    if "format" in info and "bit_rate" in info["format"]:
        try:
            total_bitrate = int(info["format"]["bit_rate"])
        except ValueError:
            total_bitrate = 0
    
    # 2. 尝试直接从视频流中获取码率（优先获取视频码率）
    if "streams" in info:
        for stream in info["streams"]:
            if stream.get("codec_type") == "video" and "bit_rate" in stream:
                try:
                    video_bitrate = int(stream["bit_rate"])
                    break
                except ValueError:
                    continue
    
    # 3. 如果视频流有码率，直接使用视频码率
    if video_bitrate > 0:
        if video_bitrate > 1000000:
            return f"{video_bitrate / 1000000:.1f} Mbps"
        else:
            return f"{video_bitrate / 1000:.0f} Kbps"
    
    # 4. 如果视频流没有码率，从streams中计算总码率
    if total_bitrate == 0 and "streams" in info:
        for stream in info["streams"]:
            if "bit_rate" in stream:
                try:
                    total_bitrate += int(stream["bit_rate"])
                except ValueError:
                    continue
    
    # 5. 转换为可读格式
    if total_bitrate > 0:
        if total_bitrate > 1000000:
            return f"{total_bitrate / 1000000:.1f} Mbps"
        else:
            return f"{total_bitrate / 1000:.0f} Kbps"
    
    return "未知"


def extract_signal_strength(info):
    """提取信号强度
    
    Args:
        info (dict): ffprobe输出的JSON信息
        
    Returns:
        str: 信号强度（0-100）
    """
    # 这里简化处理，实际项目中可以根据具体情况实现
    # 例如，通过分析流的连续性、丢包率等指标来评估信号强度
    return "80"


def extract_video_codec(info):
    """提取视频编解码器
    
    Args:
        info (dict): ffprobe输出的JSON信息
        
    Returns:
        str: 视频编解码器
    """
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video":
            return stream.get("codec_name", "unknown")
    return ""


def extract_audio_codec(info):
    """提取音频编解码器
    
    Args:
        info (dict): ffprobe输出的JSON信息
        
    Returns:
        str: 音频编解码器
    """
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "audio":
            return stream.get("codec_name", "unknown")
    return ""


def extract_resolution(info):
    """提取分辨率
    
    Args:
        info (dict): ffprobe输出的JSON信息
        
    Returns:
        str: 分辨率
    """
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video":
            width = stream.get("width", 0)
            height = stream.get("height", 0)
            if width and height:
                return f"{width}x{height}"
    return ""


def extract_video_fps(info):
    """提取视频帧率
    
    Args:
        info (dict): ffprobe输出的JSON信息
        
    Returns:
        str: 视频帧率
    """
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video":
            if "r_frame_rate" in stream:
                # r_frame_rate是分数形式，如25/1或50/1
                fps_str = stream["r_frame_rate"]
                if "/" in fps_str:
                    numerator, denominator = map(int, fps_str.split("/"))
                    if denominator != 0:
                        fps = numerator / denominator
                        # 保留一位小数
                        return f"{fps:.1f}"
                else:
                    return fps_str
    return ""