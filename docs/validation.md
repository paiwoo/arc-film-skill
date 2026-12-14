# 验证范围 · 0.1.0

2026-12-14 在 Windows 上以 Python 3.10.6、NumPy 1.26.4、Pillow 10.4.0、OpenCV 4.10.0、FFmpeg/ffprobe 8.1.1 运行。OpenCV 只使用非 GUI 函数。测试机已有 `opencv-python`，依赖文件给无桌面环境选用 `opencv-python-headless`。如果环境已有可用的 `cv2`，请不要并装两种发行包。

- 《夜航》全程离线，宽度 1280、25 fps、8 秒、200 帧、8 个切点、48 kHz 双声道，首尾共用一个场景。验收脚本核对解码画面、完整时间戳、色彩标记、声音和循环边界。
- 另用一组未随包分发的中文素材跑通 1080p、4K 和等长 AAC 复制。画面比较在缩小后执行。不同系统、字体、依赖版本和编码器可能导致像素差异。
- 格式校验和自动测试覆盖两个模板、未指定中文字体、非法路径、重复提交记录、首尾运动、静音片段、失败重试和时间轴异常。八镜测试使用本地样本检查统计逻辑，尚未提交付费模型或发布模型排名。
- 未验证 macOS、Linux、其他 Agent 的自动发现、全新机器的依赖安装、扬声器听感或社交平台的二次转码。示例画面是程序生成的虚构景象。

从仓库根目录运行测试。测试需要前述依赖，不需要模型服务。

```sh
python -m unittest discover -s tests -v
```

## 维护与打包

`skills/arc-film/` 包含运行所需的脚本、模板、依赖清单和许可。仓库外层放读者教程、样片和测试。运行时只读取 `skills/arc-film/VERSION`。更新时同步 `CHANGELOG.md`，测试通过再给相应提交打版本标签。保留已发布的标签，后续修正递增版本。

下面的命令以 `v0.1.0` 为例，只从指定版本导出文件。分别解压两包，从各自目录运行 `doctor` 和 `demo`，对照首尾画面与 `checks.json`。发布前检查文件清单、示例许可和提交身份。

```sh
git archive --format=zip --prefix=arc-film-skill/ -o arc-film-skill-v0.1.0.zip v0.1.0
git -c core.autocrlf=false archive --format=zip --prefix=arc-film/ -o arc-film-v0.1.0.zip v0.1.0:skills/arc-film
```
