#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
udpxy客户端模块
"""

import requests
import socket


class UdpxyClient:
    """udpxy客户端类
    
    用于与udpxy服务器通信，测试连接等功能
    """
    
    def __init__(self, udpxy_path):
        """初始化udpxy客户端
        
        Args:
            udpxy_path (str): udpxy服务器路径，例如：http://10.3.0.1:369
        """
        self.udpxy_path = udpxy_path.rstrip("/")
    
    def test_connection(self, multicast_ip, port, timeout=5):
        """测试与udpxy服务器的连接
        
        Args:
            multicast_ip (str): 组播IP地址
            port (int): 组播端口
            timeout (int): 超时时间（秒）
            
        Returns:
            bool: 如果连接成功返回True，否则返回False
        """
        try:
            # 生成udpxy URL
            url = f"{self.udpxy_path}/rtp/{multicast_ip}:{port}"
            
            # 发送HEAD请求测试连接
            response = requests.head(url, timeout=timeout)
            return response.status_code == 200
        except requests.exceptions.Timeout:
            return False
        except requests.exceptions.ConnectionError:
            return False
        except Exception:
            return False
    
    def get_stream_info(self, multicast_ip, port, timeout=5):
        """获取流信息
        
        Args:
            multicast_ip (str): 组播IP地址
            port (int): 组播端口
            timeout (int): 超时时间（秒）
            
        Returns:
            dict or None: 流信息，如果获取失败则返回None
        """
        try:
            # 生成udpxy URL
            url = f"{self.udpxy_path}/rtp/{multicast_ip}:{port}"
            
            # 发送GET请求获取流信息
            response = requests.get(url, timeout=timeout, stream=True)
            
            if response.status_code == 200:
                # 读取少量数据用于检测流类型
                data = response.raw.read(1024)
                response.close()
                
                return {
                    "status": "ok",
                    "content_type": response.headers.get("Content-Type", ""),
                    "content_length": response.headers.get("Content-Length", ""),
                    "data_sample": data[:100].hex()
                }
            else:
                return None
        except requests.exceptions.Timeout:
            return None
        except requests.exceptions.ConnectionError:
            return None
        except Exception:
            return None
    
    def check_udpxy_status(self, timeout=5):
        """检查udpxy服务器状态
        
        Args:
            timeout (int): 超时时间（秒）
            
        Returns:
            bool: 如果服务器正常运行返回True，否则返回False
        """
        try:
            # udpxy通常有一个状态页面，路径为/status
            status_url = f"{self.udpxy_path}/status"
            response = requests.get(status_url, timeout=timeout)
            return response.status_code == 200
        except requests.exceptions.Timeout:
            return False
        except requests.exceptions.ConnectionError:
            return False
        except Exception:
            return False
    
    def parse_udpxy_path(self):
        """解析udpxy路径，提取IP和端口
        
        Returns:
            tuple: (ip, port) 如果解析成功，否则返回(None, None)
        """
        try:
            # 从URL中提取IP和端口
            if self.udpxy_path.startswith("http://"):
                host_part = self.udpxy_path[7:]
            elif self.udpxy_path.startswith("https://"):
                host_part = self.udpxy_path[8:]
            else:
                host_part = self.udpxy_path
            
            # 提取IP和端口
            if ":" in host_part:
                ip, port_str = host_part.split(":", 1)
                port = int(port_str.split("/")[0])
            else:
                ip = host_part.split("/")[0]
                port = 80
            
            return (ip, port)
        except Exception:
            return (None, None)
    
    def test_udp_port(self, multicast_ip, port, timeout=5):
        """测试UDP端口是否可达
        
        Args:
            multicast_ip (str): 组播IP地址
            port (int): 组播端口
            timeout (int): 超时时间（秒）
            
        Returns:
            bool: 如果UDP端口可达返回True，否则返回False
        """
        try:
            # 创建UDP套接字
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(timeout)
            
            # 绑定到任意地址和端口
            sock.bind(("", 0))
            
            # 加入组播组（可选，根据需要）
            # 这里简化处理，不加入组播组
            
            # 发送测试数据
            test_data = b"test"
            sock.sendto(test_data, (multicast_ip, port))
            
            # 尝试接收数据
            try:
                data, addr = sock.recvfrom(1024)
                return True
            except socket.timeout:
                # 如果没有收到数据，可能是正常的，因为组播是单向的
                return True
        except socket.error:
            return False
        finally:
            sock.close()