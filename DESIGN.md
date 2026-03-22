# DESIGN

## 定位
该项目是一个“视频高清化处理软件”的最小可运行版本（MVP），优先保证：
- 本地可运行
- 参数可控
- 易于扩展为 GUI / API

## 非功能目标
- 兼容常见 MP4 输入
- 命令行行为可预测（可 dry-run）
- 模块化代码组织，便于替换底层处理器

## 关键技术选型
- 编程语言：Python
- 处理引擎：FFmpeg
- 编码：H.264 (`libx264`) + CRF

## 架构演进建议
- v0.2：任务队列 + 进度监听（解析 ffmpeg stderr）
- v0.3：插件化处理器（FFmpegEnhancer / RealESRGANEnhancer）
- v1.0：桌面端 GUI 或 Web 服务化
