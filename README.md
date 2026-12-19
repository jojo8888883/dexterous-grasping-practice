# UR5 与因时灵巧手的桌面抓取

[English](README.en.md)　·　[DexGraspVLA 真机部署](docs/dexgraspvla.md)　·　[Grasp What You Want 与侧抓规划](docs/side-grasp.md)

让机器人把桌上指定的物体放进篮子，手腕该从哪边靠近，手指又该什么时候合拢？我们在深圳市人工智能与机器人研究院（AIRS）用同一套 UR5 机械臂与因时灵巧手调试了两种方法。

| 从示范中学习动作 | 根据物体几何规划动作 |
|:---:|:---:|
| [![相机、分割掩码与机器人抓放](media/policy.gif)](media/policy.mp4) | [![机械臂接近目标并将其放入筐中](media/geometry.gif)](media/geometry.mp4) |
| [DexGraspVLA · 多视角录像](media/policy.mp4) | [Grasp What You Want · 桌面抓放](media/geometry.mp4) |

左图从实验人员第二次移动目标之后开始，完整录像保留了两次干预。右图是原系统的抓放片段。两段录像的目标与场景不同，分别展示各自的控制过程。

### DexGraspVLA

我们采集真机示范，用示范数据微调策略，再将模型部署到机械臂与灵巧手上。部署时，相机图像、目标掩码和手臂状态帮助我们判断模型看到的目标是否正确。把预测关节角换算成手腕轨迹后，还可以检查机械臂实际走过的路径。

[查看实验录像、轨迹对照和采样时间](docs/dexgraspvla.md)　·　[原项目](https://dexgraspvla.github.io/)

### Grasp What You Want

系统先根据语言指令分割目标，结合深度与相机标定信息确定物体在机械臂基座坐标系中的位置，再按预设动作完成接近、抓取和放置。我们在维护系统时扩展了俯抓与侧抓的切换逻辑，让侧向接近点随手腕朝向改变。

[查看侧抓方案与坐标变换示例](docs/side-grasp.md)　·　[原论文](https://arxiv.org/abs/2412.10694)

### 离线示例

```sh
python3 tools/trajectory.py examples --svg paths.svg
python3 tools/side_grasp.py
python3 -m unittest discover -s tests -v
```

两个工具用 Python 3.9+ 标准库重写了实验中的轨迹检查和接近点计算。`examples/` 是合成数据，可用于检查输入格式。实拍和轨迹图来自团队实验。完整训练数据、标定参数与设备控制工程未随仓库发布。
