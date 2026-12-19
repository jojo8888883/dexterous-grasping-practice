# Tabletop grasping with a UR5 and an Inspire Hand

[中文](README.md) · [Deployment notes](docs/dexgraspvla.md) · [Side-grasp geometry](docs/side-grasp.md)

At AIRS we used the same arm and hand to explore two ways to approach and grasp a selected object.

| [DexGraspVLA](https://dexgraspvla.github.io/) | [Grasp What You Want](https://arxiv.org/abs/2412.10694) |
|:---:|:---:|
| [![Policy rollout](media/policy.gif)](media/policy.mp4) | [![Geometric grasp](media/geometry.gif)](media/geometry.mp4) |

For the learned policy, we collected demonstrations, fine-tuned the model and deployed it on the robot. In the [full recording](media/policy.mp4), an operator moves the target twice before the grasp shown in the preview. In a separate recording, the [trajectory plot](media/trace.svg) compares the shapes of predicted wrist paths and measured tool paths. The two series have different sampling clocks.

For the geometric pipeline, the system segments the requested object and uses the depth and calibration to plan the approach. We added a choice between overhead and lateral grasps. The video shows a tabletop pick and place. The [offline example](tools/side_grasp.py) isolates the frame transform for a lateral approach.

The tasks and conditions differ, so these recordings do not establish a performance ranking. The linked papers and code credit the original authors. The recordings document our team’s work adapting the methods to this platform.

```sh
python3 tools/trajectory.py examples --svg paths.svg
python3 tools/side_grasp.py
python3 -m unittest discover -s tests -v
```

Python 3.9+ with the standard library suffices. Public inputs are synthetic. No drivers, lab settings or private training data are required.
