#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块
"""

import os
import json
from pathlib import Path


class Config:
    """配置管理类"""
    
    def __init__(self):
        """初始化配置"""
        # 配置文件路径
        self.config_dir = Path("data")
        self.config_file = self.config_dir / "config.json"
        
        # 默认配置
        self.default_config = {
            "udpxy_path": "http://10.3.0.1:369",
            "port_range": [5000, 6000],
            "timeout": 5,
            "max_workers": 10,
            "multicast_range": "238.0.0.0/8",
            "export_format": "m3u",
            "auto_save": True
        }
        
        # 加载配置
        self.config = self.load_config()
    
    def load_config(self):
        """加载配置文件"""
        try:
            if self.config_file.exists():
                with open(self.config_file, "r", encoding="utf-8") as f:
                    config = json.load(f)
                # 合并默认配置和加载的配置
                for key, value in self.default_config.items():
                    if key not in config:
                        config[key] = value
                return config
            else:
                # 如果配置文件不存在，创建默认配置文件
                self.save_config(self.default_config)
                return self.default_config
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return self.default_config
    
    def save_config(self, config=None):
        """保存配置文件"""
        try:
            # 确保配置目录存在
            self.config_dir.mkdir(exist_ok=True)
            
            # 如果没有提供配置，使用当前配置
            if config is None:
                config = self.config
            
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False
    
    def get(self, key, default=None):
        """获取配置项"""
        return self.config.get(key, default)
    
    def set(self, key, value):
        """设置配置项"""
        self.config[key] = value
        if self.config.get("auto_save", True):
            self.save_config()
    
    def reset(self):
        """重置为默认配置"""
        self.config = self.default_config.copy()
        self.save_config()
    
    def get_udpxy_url(self, multicast_ip, port):
        """生成udpxy URL"""
        return f"{self.config['udpxy_path']}/rtp/{multicast_ip}:{port}"