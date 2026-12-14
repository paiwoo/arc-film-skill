# 从《夜航》到自己的第一条片

## 先改一个镜头

按 [README](../README.md) 跑完演示后，打开 `work/orbit/film.json`。找到 `shots` 中写着 `DUST` 的那一行，把它改成 `COPPER`，保存。再试一次。

```sh
python skills/arc-film/scripts/arc.py render work/orbit --width 960 --out work/copper
```

对照 `work/copper/shots.jpg` 和 `work/orbit/preview/shots.jpg`。第二镜换了名字，其他画面的顺序、时长和音乐都保留。想用中文，先把可用的中文字体放在项目内，然后在 `film.json` 顶层加上 `"font": "fonts/serif.otf"`，文件名改成你自己的。

## 用五张照片做五秒小样

```sh
python skills/arc-film/scripts/arc.py init work/objects --template theme
python skills/arc-film/scripts/arc.py plan work/objects --unit-usd 0.05
```

这份练习把一张唱片、唱片纹路、玻璃杯、水波和铜钵连成一段。开头和结尾共用一张底图。第一次执行会列出五个缺失的文件。这里的 0.05 美元是假设的单张成本，五张各试一次的预算是 0.25 美元。已有照片可以直接使用。

1. 修改 `scenes` 里的图片文件名和提示词，调整 `shots` 里的单行名称。照片请放在 `work/objects/images/`。不必为了保住一条弧把真实物体改成球形。
2. 再运行 `plan`。看到 `missing` 为空就可以渲染。`review` 为真时打开图看一眼，确认程序找到的是你想要的轮廓。
3. 开头的第一张和最后一张由相同的 `scene` 指向同一张底图。只改其中一个片名时，工具会提醒你检查循环。拿不准字幕位置，先保持模板默认值。

```sh
python skills/arc-film/scripts/arc.py render work/objects --width 960 --out work/objects-r1
python skills/arc-film/scripts/arc.py render work/objects --width 1920 --out work/objects-hd
python skills/arc-film/scripts/arc.py verify work/objects work/objects-hd/film.mp4
```

等剪辑确定，再用 `--width 3840` 输出 4K。原图太小时，优先换清楚的源文件。片尾接回开头的流畅程度也受播放器影响，请在实际播放设备上试一次。

## 继续做上一版

把整个项目目录和上次的输出交给 Agent，告诉它需要保留和修改的部分。例如这样说。

> 保留这版音乐、字幕和其他镜头。第三镜看不出是杯口，先用现有图试一版更近的取景，放到新目录里。不要重新生成图片。

照片替换后若提示音轨偏短，先核对每镜帧数和总时长。要剪进现成音乐，参阅[卡点和音频](../skills/arc-film/references/format.md#配乐和节拍)。要做有真实地名的片子，先看[选材及核实方法](../skills/arc-film/references/directing.md)。
