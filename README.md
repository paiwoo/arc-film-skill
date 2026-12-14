# Arc Film · 圆弧快切短片

[English](README.en.md) · [看 8 秒样片《夜航》](examples/orbit.mp4) · [下载最新版本](https://github.com/paiwoo/arc-film-skill/releases/latest) · [制作教程](docs/guide.md) · [八镜模型对照](skills/arc-film/references/trials.md)

一只陶碗的边、一段弯路、一座屋顶，可以在同一条弧线上接起来。给每个画面留一个名字，跟着音乐换镜头，最后回到开场。

[![《夜航》八个镜头。星球的颜色和表面在变，地平线始终落在画面中间。](examples/frames.jpg)](examples/orbit.mp4)

《夜航》的八个星球和节拍都由本地代码生成。下载仓库后，你可以先跑一遍样片，再把画面替换成自己的照片或生成图。这个过程不用注册账号，也不用提供模型密钥。

## 交给 Agent

让能读写本地文件、执行命令的 Agent 打开这个项目，发给它下面这句话。

> 读取 `skills/arc-film/SKILL.md`，检查本地环境。先在新目录里跑一遍《夜航》，把视频和分镜图给我看。然后以「一间陶器店」为主题，选几个具有自然弧线的细节，列出分镜和预计费用。先不上传素材，也不调用付费模型。

第一次用，下载 `arc-film-skill-版本号.zip`，解压后按上面的话运行。只想安装技能，下载 `arc-film-版本号.zip`，把解压出的整个 `arc-film` 文件夹放进 Agent 支持的技能目录。更新前把作品留在技能目录外，保留旧版本，确认新示例能跑通再切换。

## 自己跑一遍

需要 Python 3.10+、支持 `libx264`、`ebur128` 和 `-fps_mode` 的 FFmpeg（建议 5.1 或更新版本），以及 ffprobe。把两个可执行文件加入 PATH。建议在独立的 Python 环境安装依赖。从仓库根目录运行以下命令。

```sh
python -m pip install -r requirements.txt
python skills/arc-film/scripts/arc.py doctor
python skills/arc-film/scripts/arc.py demo work/orbit
```

打开 `work/orbit/preview/film.mp4`。同目录有封面、分镜拼图、当版剪辑表、输入记录和验收结果。重跑时换个空目录，原来的成片会保留。只下载了技能包时，从 `arc-film` 目录运行，把命令里的 `skills/arc-film/scripts/arc.py` 换成 `scripts/arc.py`。

## 做自己的片子

| 想做什么 | 从这里开始 |
| --- | --- |
| 介绍一座城 | `init work/film --template city`，先核对真实名称和建筑细节，再选图 |
| 拍一组物件 | `init work/objects --template theme`，让同一条弧线串起不同材质 |
| 配乐卡点、中文排字、首尾循环 | [项目文件说明](skills/arc-film/references/format.md) |
| 想知道换模型值不值得 | [给两个模型同样的八道题](skills/arc-film/references/trials.md)，看第一张图和每张可用图的成本 |

表中的子命令前面加 `python skills/arc-film/scripts/arc.py`。工具读取本地静帧，负责取景、推拉、排字、节拍、合成和检查。图片由你提供，或由 Agent 使用你指定的模型制作。新镜头的地方知识、授权和观感需要人来判断。详见[实际验证范围](docs/validation.md)。

## 许可与参考

本仓库的原创代码、说明、测试题和《夜航》示例以 [MIT](LICENSE) 授权。FFmpeg、Python 依赖、字体和个人带入的素材分别遵循各自的许可证。仓库不附带工具二进制文件、第三方成片或参考配乐。

形式上受圆弧匹配剪辑作品启发。参考了 [China](https://github.com/zahT3/china) 的制作复盘、[circular-world-film](https://github.com/Kevin-730325/Opus5.5-Promo-skill) 的构图思路、[city-arc-promo](https://github.com/nigeltot/hajde-skills) 的城市选材方法和 [wish-motion](https://github.com/wish-motion/skills) 的质量检查思路。运行本项目无需安装这些仓库。
