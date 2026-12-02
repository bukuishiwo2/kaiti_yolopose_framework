# 第三章写作资料｜动态环境下的语义事件感知

本章服务于《动态环境下融合语义感知的多智能体协同规划研究》。正文交代人体行为候选何时形成，空间证据怎样与行为对应，以及任务生成模块拿到哪些信息。当前主线冻结 YOLO Pose 与 32 帧 LSTM，Clinic 使用视频源登记区域来提供可核验空间输入。

| 写作内容 | 直接使用的文件 |
|---|---|
| 章节结构、可改写正文、图注和实验口径 | [第三章写作稿](writing.md) |
| 数据集组成和原始视频划分 | [70 段清单](data/dataset_split.csv) |
| 稳定帧指标与混淆计数 | [模型汇总](data/frame_metrics.csv) · [逐视频](data/frame_per_video.csv) · [混淆矩阵图](figures/frame_confusion.png) |
| 异常发现、触发时间和待核验目标 | [14 段事件结果](data/event_per_video.csv) · [逐帧得分](data/event_frames.csv) |
| 真实骨架与时序输出 | [跌倒正例图](figures/fall-05_timeline.png) · [第二个正例图](figures/fall-07_timeline.png) · [日常误触发图](figures/adl-37_timeline.png) · [关键点](data/example_keypoints.csv) |
| 行为与空间观测同步 | [DUCT 配对图](figures/duct_rgbd_association.png) · [配对时序](data/duct_rgbd_pairs.csv) · [两轮汇总](data/duct_rgbd_summary.csv) |
| 模型选型与辅助材料 | [几何特征对照](data/geometry_feature_metrics.csv) · [逐种子](data/geometry_feature_per_seed.csv) · [几何融合](data/geometry_fusion_metrics.csv) · [逐种子](data/geometry_fusion_per_seed.csv) · [微调损失图](figures/lstm_training_history.png) · [训练历史](data/lstm_training_history.csv) |
| 配置与数据来源 | [来源和 SHA-256](data/source_manifest.json) |

## 标注视频

| 视频 | 标注跌倒区间（秒） | 稳定候选（源视频秒） | 说明 |
|---|---:|---:|---|
| [fall-05](media/fall-05_annotated.mp4) | 2.600–5.000 | 4.033 | 展示从站立、下落到稳定候选的过程 |
| [fall-07](media/fall-07_annotated.mp4) | 2.800–5.167 | 3.333 | 第二个正确识别样例 |

视频保留源时间，逐帧绘制实际识别出的关键点并显示分数、阈值、标注区间和候选时间。骨架使用框内归一化坐标，适合观察姿态变化。素材的署名、修改说明和许可见 [UR Fall 来源说明](media/ATTRIBUTION.md)。

## 图表复现

用 Python 3、NumPy、Matplotlib 及带 `libx264` 的 FFmpeg 从已提交的 CSV 重建图片和视频。原始视频和模型权重用于上游推理，图表重建只读取本目录。

```bash
python3 reports/chapter3/render.py
```
