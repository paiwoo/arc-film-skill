# 八镜对照怎么做

要比较两个模型，先把请求固定下来。下面两个名字是示例代号。

```sh
python skills/arc-film/scripts/arc.py bench work/a --model model-a
python skills/arc-film/scripts/arc.py bench work/b --model model-b
python skills/arc-film/scripts/arc.py compare work/a work/b --out work/check-01
```

刚建好就可以执行第三条命令。空白项会标成 `pending`。你会看到对照表的样子，不会产生生图费用。

## 开始一轮真实测试

1. 各模型使用 `prompts.json` 里相同的 `instruction` 加上单题的 `prompt`，不要把 `check` 当成提示词。八题覆盖空间层次、叶脉、建筑、雕刻、分层、切面、不规则纹理和透光结构。
2. 先在 `attempts.json` 的 `settings` 记录模型版本、尺寸、质量、参考条件、随机种子支持情况和日期。若参数无法对齐，在结论里说明差异。同一案例更换模型时另开目录。工具不连接服务，不提交付费任务。
3. 结果按 `image` 的路径存放。保留第一次尝试，失败也要记。`status` 可填 `pending`、`done` 或 `failed`。成功出图后按 `check` 人工判断，给 `accepted` 填 `true` 或 `false`，在 `reason` 里简述具体差异。无法判断时留 `null`。不要让测弧分数替代这一步。
4. 实际用时和美元费用填 `seconds`、`usd`。免费填 0，未知保留 `null`。要重试就在数组中新增一行，保留同一 `case`，让 `attempt` 递增，使用新文件名。先处理上一笔未结束的任务，已经接受的题目无需重试。
5. 另选空目录再次执行 `compare`。`first-pass.jpg` 按命令输入顺序并排显示每题第一张，隐藏模型名，适合先看图再看数据。`metrics.json` 包含实际顺序、汇总、单题摘要和测弧结果。

`first_pass` 看每题第一张实际生成的图，`first_request_pass` 看第一次请求。两项都以 8 题为分母。比如第一次请求失败，第二次出了第一张图并被接受，前一项记为通过，后一项记为未通过。整题都没出图时两项均不计通过。还有任务在等结果或图片未判断时，两项都留空。

`usd_per_accepted` 用所有尝试的总费用除以最终接受的题数。存在未知费用或没有可用图时不报单价。总用时为各次任务时长之和，和并行测试的墙钟时间有区别。提醒使用者自行核对模型确实收到相同输入，文件一致性检查只能验证本地题本。

八个例子适合帮你选下一条片子的工具。一次抽样不足以得出普适的模型排名。
