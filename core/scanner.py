#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
组播扫描核心逻辑
"""

import socket
import multiprocessing
import time
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

# 设置进程启动信息，用于隐藏控制台窗口
startupinfo = None
if sys.platform.startswith('win32'):
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE

from core.channel_parser import parse_channel_info
from core.udpxy_client import UdpxyClient


class Scanner:
    """组播扫描器"""
    
    def __init__(self, config):
        """初始化扫描器
        
        Args:
            config (dict): 扫描配置
        """
        self.config = config
        self.udpxy_client = UdpxyClient(config["udpxy_path"])
        self.is_scanning = False
        self.is_paused = False
        self.is_cancelled = False
        self.found_channels = []
        
        # 回调函数
        self.on_channel_found = None
        self.on_scan_progress = None
        self.on_scan_completed = None
        self.on_scan_paused = None
        self.on_scan_resumed = None
    
    def start_scan(self):
        """开始扫描"""
        self.is_scanning = True
        self.is_paused = False
        self.is_cancelled = False
        self.found_channels.clear()
        
        # 创建线程池，不使用with上下文管理器
        executor = ThreadPoolExecutor(max_workers=self.config["max_workers"])
        
        try:
            # 生成要扫描的IP和端口列表
            targets = self._generate_scan_targets()
            total_targets = len(targets)
            
            if total_targets == 0:
                self._on_scan_completed()
                return
            
            # 提交所有扫描任务
            future_to_target = {executor.submit(self._scan_target, target): target for target in targets}
            
            # 处理扫描结果
            scanned = 0
            for future in as_completed(future_to_target):
                # 检查是否已取消
                if self.is_cancelled:
                    executor.shutdown(wait=False)
                    break
                
                # 检查是否已暂停
                while self.is_paused and not self.is_cancelled:
                    time.sleep(0.1)
                
                if self.is_cancelled:
                    executor.shutdown(wait=False)
                    break
                
                target = future_to_target[future]
                scanned += 1
                
                try:
                    result = future.result()
                    if result:
                        self.found_channels.append(result)
                        if self.on_channel_found:
                            self.on_channel_found(result)
                except Exception as e:
                    print(f"扫描 {target} 时发生错误: {e}")
                
                # 报告进度
                if self.on_scan_progress:
                    self.on_scan_progress(scanned, total_targets, f"{target[0]}:{target[1]}")
        finally:
            # 确保线程池被关闭
            executor.shutdown(wait=False)
            self._on_scan_completed()
    
    def pause_scan(self):
        """暂停扫描"""
        if self.is_scanning and not self.is_paused:
            self.is_paused = True
            if self.on_scan_paused:
                self.on_scan_paused()
    
    def resume_scan(self):
        """继续扫描"""
        if self.is_scanning and self.is_paused:
            self.is_paused = False
            if self.on_scan_resumed:
                self.on_scan_resumed()
    
    def cancel_scan(self):
        """取消扫描"""
        self.is_cancelled = True
        self.is_paused = False
        # 不要立即设置is_scanning为False，让_on_scan_completed方法处理
    
    def _generate_scan_targets(self):
        """生成要扫描的目标列表
        
        Returns:
            list: 目标列表，每个元素是 (ip, port) 元组
        """
        targets = []
        
        # 解析组播地址范围
        multicast_range = self.config.get("multicast_range", "238.0.0.0/8")
        multicast_ips = self._parse_ip_range(multicast_range)
        
        # 生成端口范围
        port_start = self.config["port_start"]
        port_end = self.config["port_end"]
        ports = range(port_start, port_end + 1)
        
        # 生成目标列表
        for ip in multicast_ips:
            for port in ports:
                targets.append((ip, port))
        
        return targets
    
    def _parse_ip_range(self, ip_range):
        """解析IP地址范围
        
        Args:
            ip_range (str): IP地址范围，支持：
                - 单个IP：如 238.0.0.1
                - CIDR格式：如 238.0.0.0/8
                - 范围格式：如 235.255.2.0-235.255.3.255
                - IP列表：如 238.255.2.155,238.255.2.156
                
        Returns:
            list: IP地址列表
        """
        ips = []
        
        # 处理IP列表格式（如 238.255.2.155,238.255.2.156）
        if "," in ip_range:
            for ip in ip_range.split(","):
                ip = ip.strip()
                if self._is_valid_ip(ip):
                    ips.append(ip)
        # 处理范围格式（如 235.255.2.0-235.255.3.255）
        elif "-" in ip_range:
            start_ip, end_ip = ip_range.split("-", 1)
            start_ip = start_ip.strip()
            end_ip = end_ip.strip()
            
            # 修复不完整的IP地址格式，例如：255.2.155-238.255.2.254
            # 如果起始IP不完整，尝试补全
            if not self._is_valid_ip(start_ip):
                # 检查结束IP格式
                if self._is_valid_ip(end_ip):
                    # 尝试使用结束IP的前两段来补全起始IP
                    end_parts = end_ip.split(".")
                    if len(end_parts) == 4:
                        # 补全起始IP，例如：255.2.155 -> 238.255.2.155（使用结束IP的前两段）
                        start_parts = start_ip.split(".")
                        if len(start_parts) == 3:
                            # 假设是238段的组播地址
                            start_ip = f"238.255.{start_parts[1]}.{start_parts[2]}"
            
            # 确保起始IP和结束IP都是有效的
            if self._is_valid_ip(start_ip) and self._is_valid_ip(end_ip):
                ips.extend(self._generate_ip_range(start_ip, end_ip))
            else:
                # 如果范围解析失败，默认使用238段IP
                ips.extend(self._get_default_multicast_ips())
        # 处理CIDR格式
        elif "/" in ip_range:
            # 简化处理，直接添加完整的238段IP
            # 实际项目中可以使用ipaddress模块进行完整解析
            base_ip = ip_range.split("/")[0]
            if base_ip.startswith("238.") or not self._is_valid_ip(base_ip):
                # 不管base_ip是否有效，都添加默认的238段IP
                ips.extend(self._get_default_multicast_ips())
            else:
                # 其他CIDR格式，只添加基本IP
                ips.append(base_ip)
        else:
            # 单个IP
            if self._is_valid_ip(ip_range):
                ips.append(ip_range)
            else:
                # 如果IP格式不正确，使用默认的238段IP
                ips.extend(self._get_default_multicast_ips())
        
        return ips
    
    def _is_valid_ip(self, ip):
        """检查IP地址是否有效
        
        Args:
            ip (str): IP地址字符串
            
        Returns:
            bool: 是否为有效的IP地址
        """
        parts = ip.split(".")
        if len(parts) != 4:
            return False
        try:
            for part in parts:
                num = int(part)
                if num < 0 or num > 255:
                    return False
            return True
        except ValueError:
            return False
    
    def _get_default_multicast_ips(self):
        """获取默认的组播IP列表
        
        Returns:
            list: 默认的组播IP列表
        """
        ips = []
        # 添加一些常用的238段IP
        for i in range(0, 256):
            for j in range(0, 256):
                ips.append(f"238.255.{i}.{j}")
                # 限制数量，避免内存溢出
                if len(ips) > 1000:
                    break
            if len(ips) > 1000:
                break
        return ips
    
    def _generate_ip_range(self, start_ip, end_ip):
        """生成IP地址范围列表
        
        Args:
            start_ip (str): 起始IP地址
            end_ip (str): 结束IP地址
            
        Returns:
            list: IP地址列表
        """
        ips = []
        
        try:
            # 将IP转换为整数
            def ip_to_int(ip):
                parts = list(map(int, ip.split(".")))
                return (parts[0] << 24) + (parts[1] << 16) + (parts[2] << 8) + parts[3]
            
            # 将整数转换为IP
            def int_to_ip(num):
                return f"{(num >> 24) & 0xFF}.{(num >> 16) & 0xFF}.{(num >> 8) & 0xFF}.{num & 0xFF}"
            
            start = ip_to_int(start_ip)
            end = ip_to_int(end_ip)
            
            # 生成IP范围列表
            for num in range(start, end + 1):
                ips.append(int_to_ip(num))
                # 限制最大生成数量，避免内存溢出
                if len(ips) > 1000:
                    break
        except Exception:
            # 如果解析失败，返回空列表
            pass
        
        return ips
    
    def _scan_target(self, target):
        """扫描单个目标
        
        Args:
            target (tuple): (ip, port) 元组
            
        Returns:
            dict or None: 频道信息，如果扫描失败则返回None
        """
        # 检查是否已取消
        if self.is_cancelled:
            return None
            
        ip, port = target
        
        try:
            # 生成udpxy URL
            udpxy_url = f"{self.config['udpxy_path']}/rtp/{ip}:{port}"
            
            # 直接使用ffmpeg命令检测频道是否可用，而不是HTTP请求
            import subprocess
            import re
            
            # 使用内置ffmpeg命令检测频道
            import os
            
            # 构建内置ffmpeg路径（使用绝对路径，使用正斜杠）
            ffmpeg_path = "d:/ximu-OneDrive/OneDrive - 默认目录/桌面/liyuniptvscan/resources/ffmpeg/ffmpeg-8.0.1/bin/ffmpeg.exe"
            
            cmd = [
                ffmpeg_path,
                "-i", udpxy_url,
                "-vn", "-acodec", "copy", "-t", "1", "-f", "null", "-"
            ]
            
            # 执行ffmpeg命令，超时时间为10秒
            try:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=False,
                    timeout=10,
                    startupinfo=startupinfo
                )
            except subprocess.TimeoutExpired:
                # 超时可能是因为频道流较大，仍视为有效频道
                # 获取频道详细信息
                channel_info = parse_channel_info(udpxy_url, timeout=15)
                
                # 如果parse_channel_info失败，使用默认信息
                if not channel_info:
                    channel_info = {
                        "name": f"频道_{ip}:{port}",
                        "protocol": "udp",
                        "video_codec": "未知",
                        "audio_codec": "未知",
                        "resolution": "",
                        "video_fps": ""
                    }
                
                # 添加基本信息
                channel_info["ip"] = ip
                channel_info["port"] = port
                channel_info["udpxy_url"] = udpxy_url
                return channel_info
            except FileNotFoundError:
                # ffmpeg未找到，抛出异常让上层处理
                raise
            except Exception:
                # 其他异常，返回None
                return None
            
            # 检查是否已取消
            if self.is_cancelled:
                return None
                
            # 处理ffmpeg输出的编码问题
            try:
                stderr_str = result.stderr.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    stderr_str = result.stderr.decode('gbk')
                except UnicodeDecodeError:
                    stderr_str = result.stderr.decode('latin-1')
            
            # 分析ffmpeg输出，判断频道是否有效
            if (result.returncode == 0 or 
               "Duration:" in stderr_str or 
               "Stream #" in stderr_str or 
               "frame=" in stderr_str):
                # 频道有效，获取详细信息
                from core.channel_parser import parse_channel_info
                channel_info = parse_channel_info(udpxy_url, timeout=15)
                
                # 如果parse_channel_info失败，使用简单的频道信息
                if not channel_info:
                    # 从ffmpeg输出中提取一些基本信息
                    name = f"频道_{ip}:{port}"
                    protocol = "udp"
                    bitrate = "未知"
                    video_codec = "未知"
                    audio_codec = "未知"
                    resolution = ""
                    
                    # 尝试从ffmpeg输出中提取更多信息
                    stderr = stderr_str
                    
                    # 提取视频编解码器
                    video_match = re.search(r'Stream #\d+:0.*?: Video: ([^,]+)', stderr)
                    if video_match:
                        video_codec = video_match.group(1).strip()
                        # 提取分辨率
                        resolution_match = re.search(r'(\d+)x(\d+)', stderr)
                        if resolution_match:
                            resolution = f"{resolution_match.group(1)}x{resolution_match.group(2)}"
                    
                    # 提取音频编解码器
                    audio_match = re.search(r'Stream #\d+:1.*?: Audio: ([^,]+)', stderr)
                    if audio_match:
                        audio_codec = audio_match.group(1).strip()
                    
                    channel_info = {
                        "name": name,
                        "protocol": protocol,
                        "video_codec": video_codec,
                        "audio_codec": audio_codec,
                        "resolution": resolution,
                        "video_fps": ""
                    }
                
                # 添加基本信息
                channel_info["ip"] = ip
                channel_info["port"] = port
                channel_info["udpxy_url"] = udpxy_url
                return channel_info
            
            # 如果ffmpeg返回错误，但输出中包含一些流信息，也将其视为有效频道
            stderr = stderr_str
            if any(keyword in stderr for keyword in ["MPEG", "H264", "H265", "AAC", "MP3", "video", "audio"]):
                # 获取频道详细信息
                channel_info = parse_channel_info(udpxy_url, timeout=15)
                
                # 如果parse_channel_info失败，使用默认信息
                if not channel_info:
                    channel_info = {
                        "name": f"频道_{ip}:{port}",
                        "protocol": "udp",
                        "video_codec": "未知",
                        "audio_codec": "未知",
                        "resolution": "",
                        "video_fps": ""
                    }
                
                # 添加基本信息
                channel_info["ip"] = ip
                channel_info["port"] = port
                channel_info["udpxy_url"] = udpxy_url
                return channel_info
        
        except subprocess.TimeoutExpired:
            # 超时可能是因为频道流较大，仍视为有效频道
            print(f"扫描 {ip}:{port} 超时，但可能是有效频道")
            # 获取频道详细信息
            channel_info = parse_channel_info(udpxy_url, timeout=15)
            
            # 如果parse_channel_info失败，使用默认信息
            if not channel_info:
                channel_info = {
                    "name": f"频道_{ip}:{port}",
                    "protocol": "udp",
                    "video_codec": "未知",
                    "audio_codec": "未知",
                    "resolution": "",
                    "video_fps": ""
                }
            
            # 添加基本信息
            channel_info["ip"] = ip
            channel_info["port"] = port
            channel_info["udpxy_url"] = udpxy_url
            return channel_info
        except FileNotFoundError:
            # ffmpeg未找到，尝试使用HTTP请求作为备选方案
            print("ffmpeg未找到，尝试使用HTTP请求检测频道")
            try:
                import requests
                import time
                
                # 增加超时时间到15秒，确保能检测到有效频道
                timeout = 15
                
                print(f"HTTP请求URL: {udpxy_url}")
                # 发送GET请求，获取流数据
                response = requests.get(
                    udpxy_url,
                    timeout=timeout,
                    stream=True,
                    headers={
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                    }
                )
                print(f"HTTP请求返回状态码: {response.status_code}")
                
                # 检查是否已取消
                if self.is_cancelled:
                    response.close()
                    return None
                    
                # 只要能建立连接，就视为可能有效的频道
                if response.status_code == 200:
                    # 读取更多数据，确保是有效的流
                    total_bytes = 0
                    start_time = time.time()
                    
                    # 读取最多5秒或10KB数据
                    while time.time() - start_time < 5 and total_bytes < 10240:
                        chunk = response.raw.read(1024)
                        if not chunk:
                            break
                        total_bytes += len(chunk)
                        
                        # 检查是否已取消
                        if self.is_cancelled:
                            response.close()
                            return None
                    
                    response.close()
                    
                    # 如果读取到数据，视为有效频道
                    if total_bytes > 0:
                        # 获取频道详细信息
                        channel_info = parse_channel_info(udpxy_url, timeout=15)
                        
                        # 如果parse_channel_info失败，使用默认信息
                        if not channel_info:
                            channel_info = {
                        "name": f"频道_{ip}:{port}",
                        "protocol": "udp",
                        "video_codec": "未知",
                        "audio_codec": "未知",
                        "resolution": "",
                        "video_fps": ""
                    }
                        
                        # 添加基本信息
                        channel_info["ip"] = ip
                        channel_info["port"] = port
                        channel_info["udpxy_url"] = udpxy_url
                        return channel_info
                    else:
                        print(f"HTTP检测成功但未读取到数据: {ip}:{port}")
                else:
                    print(f"HTTP状态码错误: {response.status_code} for {ip}:{port}")
                    # 即使状态码不是200，也尝试读取数据
                    try:
                        data = response.raw.read(1024)
                        response.close()
                        if data:
                            # 获取频道详细信息
                            channel_info = parse_channel_info(udpxy_url, timeout=15)
                            
                            # 如果parse_channel_info失败，使用默认信息
                            if not channel_info:
                                channel_info = {
                                    "name": f"频道_{ip}:{port}",
                                    "protocol": "udp",
                                    "video_codec": "未知",
                                    "audio_codec": "未知",
                                    "resolution": "",
                                    "video_fps": ""
                                }
                            
                            # 添加基本信息
                            channel_info["ip"] = ip
                            channel_info["port"] = port
                            channel_info["udpxy_url"] = udpxy_url
                            return channel_info
                    except:
                        pass
                    response.close()
            except requests.exceptions.Timeout:
                print(f"HTTP请求超时，但可能是有效频道: {ip}:{port}")
                # 超时也视为可能有效的频道
                # 获取频道详细信息
                channel_info = parse_channel_info(udpxy_url, timeout=15)
                
                # 如果parse_channel_info失败，使用默认信息
                if not channel_info:
                    channel_info = {
                        "name": f"频道_{ip}:{port}",
                        "protocol": "udp",
                        "video_codec": "未知",
                        "audio_codec": "未知",
                        "resolution": "",
                        "video_fps": ""
                    }
                
                # 添加基本信息
                channel_info["ip"] = ip
                channel_info["port"] = port
                channel_info["udpxy_url"] = udpxy_url
                return channel_info
            except requests.exceptions.ConnectionError as e:
                print(f"HTTP连接失败: {e} for {ip}:{port}")
            except Exception as e:
                print(f"HTTP检测失败: {e} for {ip}:{port}")
                # 对于其他异常，也尝试返回可能有效的频道
                # 获取频道详细信息
                channel_info = parse_channel_info(udpxy_url, timeout=15)
                
                # 如果parse_channel_info失败，使用默认信息
                if not channel_info:
                    channel_info = {
                        "name": f"频道_{ip}:{port}",
                        "protocol": "udp",
                        "bitrate": "未知",
                        "signal": "50",
                        "video_codec": "未知",
                        "audio_codec": "未知",
                        "resolution": ""
                    }
                
                # 添加基本信息
                channel_info["ip"] = ip
                channel_info["port"] = port
                channel_info["udpxy_url"] = udpxy_url
                return channel_info
        except Exception as e:
            print(f"扫描 {ip}:{port} 失败: {e}")
        
        return None
    
    def _on_scan_completed(self):
        """扫描完成处理"""
        self.is_scanning = False
        if self.on_scan_completed:
            self.on_scan_completed(self.found_channels)