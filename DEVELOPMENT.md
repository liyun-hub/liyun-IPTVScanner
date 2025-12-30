# 栗云IPTV搜索工具开发文档

## 1. 项目概述

栗云IPTV搜索工具是一款用于搜索和管理IPTV组播频道的应用程序，支持图形界面、高效扫描、多格式导出等功能。

### 1.1 项目信息

- **项目名称**：栗云IPTV搜索工具
- **版本**：V1.0
- **GitHub仓库**：[https://github.com/liyun-hub/liyun-IPTVScanner](https://github.com/liyun-hub/liyun-IPTVScanner)
- **开源协议**：MIT

### 1.1 技术栈

- **开发语言**：Python 3.7+
- **GUI框架**：Tkinter
- **媒体处理**：FFmpeg/FFprobe
- **网络通信**：requests
- **并发处理**：concurrent.futures

### 1.2 核心功能模块

| 模块 | 主要职责 | 文件位置 |
|------|----------|----------|
| 扫描器 | 组播频道扫描 | core/scanner.py |
| 频道解析 | 频道信息提取 | core/channel_parser.py |
| udpxy客户端 | udpxy通信 | core/udpxy_client.py |
| 主窗口 | GUI主界面 | gui/main_window.py |
| 配置面板 | 扫描参数配置 | gui/config_panel.py |
| 频道列表 | 频道显示和管理 | gui/channel_list.py |
| 配置管理 | 配置文件处理 | utils/config.py |
| 导出功能 | 频道导出 | utils/export.py |
| 日志管理 | 日志记录 | utils/logger.py |

## 2. 核心模块设计

### 2.1 Scanner模块

**功能**：负责组播频道的扫描逻辑，包括生成扫描目标、并发扫描、结果处理等。

**主要类**：
- `Scanner`：扫描器核心类，负责管理扫描过程和结果

**关键方法**：
- `start_scan()`：开始扫描
- `pause_scan()`：暂停扫描
- `resume_scan()`：继续扫描
- `cancel_scan()`：取消扫描
- `_generate_scan_targets()`：生成扫描目标列表
- `_parse_ip_range()`：解析IP地址范围
- `_scan_target()`：扫描单个目标

**设计要点**：
- 使用线程池实现并发扫描
- 支持暂停、继续、取消扫描
- 可配置的扫描参数
- 支持多种IP范围格式

### 2.2 ChannelParser模块

**功能**：负责从媒体流中提取频道信息，包括频道名称、编解码器信息、分辨率、帧率等。

**主要函数**：
- `parse_channel_info()`：解析频道信息
- `is_ffprobe_available()`：检查ffprobe是否可用
- `extract_channel_name()`：提取频道名称
- `extract_protocol()`：提取协议类型
- `extract_video_codec()`：提取视频编解码器
- `extract_audio_codec()`：提取音频编解码器
- `extract_resolution()`：提取分辨率
- `extract_video_fps()`：提取视频帧率

**设计要点**：
- 使用ffprobe获取媒体流信息
- 支持多种编码格式处理
- 从MPEG-TS流中提取节目信息
- 智能解析不同来源的频道名称

### 2.3 GUI模块

**功能**：负责用户界面的显示和交互。

**主要类**：
- `MainWindow`：主窗口类，整合所有UI组件
- `ConfigPanel`：配置面板，用于设置扫描参数
- `ChannelList`：频道列表，用于显示和管理扫描结果

**设计要点**：
- 模块化设计，便于维护和扩展
- 响应式布局，适应不同屏幕尺寸
- 清晰的用户交互流程
- 实时进度显示

## 3. API文档

### 3.1 Scanner类

#### 3.1.1 初始化

```python
scanner = Scanner(config)
```

**参数**：
- `config`：字典类型，扫描配置

**配置项**：
- `udpxy_path`：udpxy服务器地址
- `port_start`：扫描起始端口
- `port_end`：扫描结束端口
- `timeout`：超时时间（秒）
- `max_workers`：并发数量
- `multicast_range`：组播IP范围

#### 3.1.2 start_scan()

```python
scanner.start_scan()
```

**功能**：开始扫描组播频道

**返回值**：无

#### 3.1.3 pause_scan()

```python
scanner.pause_scan()
```

**功能**：暂停扫描

**返回值**：无

#### 3.1.4 resume_scan()

```python
scanner.resume_scan()
```

**功能**：继续扫描

**返回值**：无

#### 3.1.5 cancel_scan()

```python
scanner.cancel_scan()
```

**功能**：取消扫描

**返回值**：无

### 3.2 parse_channel_info()

```python
channel_info = parse_channel_info(udpxy_url, timeout=5)
```

**功能**：解析频道信息

**参数**：
- `udpxy_url`：udpxy URL
- `timeout`：超时时间（秒），默认为5秒

**返回值**：
- 字典类型，包含频道信息，或None（解析失败时）

**返回字段**：
- `name`：频道名称
- `protocol`：协议类型
- `video_codec`：视频编解码器
- `audio_codec`：音频编解码器
- `resolution`：分辨率
- `video_fps`：视频帧率

## 4. 开发流程

### 4.1 环境搭建

1. 安装Python 3.7+
2. 安装依赖库：
   ```bash
   pip install -r requirements.txt
   ```
3. 运行主程序：
   ```bash
   python main.py
   ```

### 4.2 调试模式

程序运行时，日志信息会同时输出到控制台和日志文件中。日志文件位于 `data/scanner.log`。

### 4.3 代码规范

- 遵循PEP 8代码风格
- 使用类型提示
- 添加适当的注释
- 编写单元测试

### 4.4 测试

项目包含多个测试脚本，用于测试不同功能模块：

- `test_channel_parse.py`：测试频道信息解析
- `test_simple_scan.py`：测试简单扫描功能
- `test_scan_full.py`：测试完整扫描流程
- `test_gui_simulation.py`：模拟GUI环境测试

运行测试：

```bash
python test_channel_parse.py
```

### 4.5 打包程序

使用PyInstaller打包程序：

```bash
pyinstaller --onefile --windowed --name="IPTVScanner" --add-data "resources;resources" main.py
```

## 5. 扩展指南

### 5.1 添加新的导出格式

1. 在 `utils/export.py` 中添加新的导出函数
2. 在 `gui/channel_list.py` 中添加新的格式选项
3. 更新相关文档

### 5.2 支持新的媒体格式

1. 修改 `core/channel_parser.py` 中的解析逻辑
2. 添加新的编解码器识别
3. 测试新格式的解析效果

### 5.3 改进扫描算法

1. 修改 `core/scanner.py` 中的扫描逻辑
2. 优化IP范围生成算法
3. 改进并发扫描策略

## 6. 常见问题与解决方案

### 6.1 开发环境问题

**Q: 安装依赖时出现错误？**
A: 确保使用了正确的Python版本（3.7+），并尝试使用pip install --upgrade pip更新pip。

**Q: 运行测试脚本时提示缺少模块？**
A: 确保已经安装了所有依赖库，并且当前目录在Python路径中。

### 6.2 功能开发问题

**Q: 如何添加新的GUI组件？**
A: 在适当的GUI类中添加组件，并绑定相应的事件处理函数。

**Q: 如何处理不同编码的媒体流？**
A: 在 `channel_parser.py` 中添加对新编码格式的支持。

### 6.3 性能优化问题

**Q: 扫描速度太慢怎么办？**
A: 可以优化以下几个方面：
1. 减少扫描范围
2. 调整并发数量
3. 优化ffprobe命令，减少不必要的输出
4. 改进IP生成算法

## 7. 版本控制

### 7.1 版本命名规则

使用语义化版本号：`MAJOR.MINOR.PATCH`

- **MAJOR**：重大功能更新或架构变更
- **MINOR**：新功能或重要改进
- **PATCH**：bug修复或小改进

### 7.2 分支管理

- `main`：稳定版本分支
- `develop`：开发分支
- `feature/*`：新功能开发分支
- `bugfix/*`：bug修复分支

## 8. 贡献指南

1. Fork 项目仓库
2. 创建功能分支：`git checkout -b feature/AmazingFeature`
3. 提交更改：`git commit -m 'Add some AmazingFeature'`
4. 推送到分支：`git push origin feature/AmazingFeature`
5. 提交 Pull Request

### 8.1 代码审查

- 确保代码符合项目规范
- 包含适当的测试
- 更新相关文档
- 遵循项目架构设计

## 9. 许可证

本项目采用 MIT 许可证，详见 LICENSE 文件。
