# 千早爱音 · MyGO!!!!! 演出服

这是以随附四视图为依据制作的非官方 YSM 玩家模型。使用平面五官，无鼻子。模型包含分层粉色长发、蓝色耳饰和短外套、左袖黄纹、黑色颈圈与小吊坠、前短后长的分片裙和带银色拉链的短靴。

![从同一模型渲染的四视图](previews/views.png)

## 安装

目标为 Minecraft Java 1.21.1、NeoForge 21.1.x、Yes Steve Model 2.6.5。**已通过文件校验和 Blockbench 回写，未启动 Minecraft，游戏内效果未验证。**

1. 将 [chihaya_anon_mygo.zip](dist/chihaya_anon_mygo.zip) 直接放到游戏实例的 `config/yes_steve_model/custom/`。ZIP 根目录包含 `ysm.json`，请保留文件名。也可将 [chihaya_anon_mygo 文件夹](pack/chihaya_anon_mygo/) 整个复制到该目录。二选一即可。
2. 在本地使用对应版本的 YSM 重载模型或重新进入游戏。默认按 `Alt+Y`，在选择界面找到「千早爱音 · MyGO!!!!! 演出服」。键位冲突时以实例的按键设置为准。
3. 源码总包包含项目资料、贴图和测试，安装时只复制第 1 步中的模型包。无需把模型放进 `mods` 或 `resourcepacks`。

未生成加密的 `.ysm`。当前资源保留了正常的 YSM 文件夹和 ZIP 结构，可直接编辑。

## 查看效果

| 文件 | 内容 |
|---|---|
| [四视图](previews/views.png) · [斜视](previews/three_quarter.png) · [面部特写](previews/portrait.png) | 由导出后的模型与 PNG 渲染 |
| [旋转 GIF](previews/turntable.gif) · [步行 GIF](previews/walk.gif) | 72 帧转台与 24 帧步态周期 |
| [姿态检查](previews/proof.png) · [其他动作](previews/actions.png) | 蹲行、骑乘、睡眠、转头、手臂、游泳等离线抽帧 |
| [验证报告](VALIDATION.md) | 文件检查、版本、设计取舍、已知限制和未测项目 |

## 修改模型

- 在 Blockbench 5.x 打开 [主工程](editable/chihaya_anon.bbmodel) 或 [第一人称手臂工程](editable/chihaya_anon_arm.bbmodel)。两者都内嵌同一张 512×512 RGBA 贴图。主工程包含主动作、手持动作和轮盘动作。各类动作的运行时分文件以 [animations](pack/chihaya_anon_mygo/animations/) 为准。单独修改几何时保留原 `ysm.json` 和动画索引。
- 可单独编辑 [主几何](pack/chihaya_anon_mygo/models/main.json)、[手臂几何](pack/chihaya_anon_mygo/models/arm.json) 与 [贴图](pack/chihaya_anon_mygo/textures/default.png)。手工改 UV 时同步对应手臂，关闭贴图插值，保留边界像素。两份工程的内嵌 PNG 各自独立保存。
- 发帽和刘海分别位于 `HairCap`、`HairFringe`，后发沿 `LongHair → HairBackUpper → HairBackLower` 分段。脸画在 `Head` 的 north 面。闭眼时 `Blink` 将平面闭眼贴片移到脸部表面。腹部色差仅画在 `UpperBody` 的一个正面 UV 内。+X 为角色自身左侧，-Z 为正面。
- 外套的 `JacketBody`、`CollarL/R` 和 `SleeveL/R` 可独立修改。裙摆由 `SkirtWaist` 下的前、侧、后分片和 `SkirtPoint`、`TrainL/R`、`TrainCenter` 控制。靴筒跟随小腿，鞋跟与鞋头跟随脚部。表示左右的 L/R 指各自独立的组名。
- 主臂的静态外展角从 18° 调为 8.7°，手持动作相应补偿。第一人称肩部按同版本手臂模板内移 2.25、下移 1.25，根组零旋转。手、袖口和衣袖保留逐面的对应关系。

## 重建和校验

在本项目根目录操作。Python 3.12、NumPy 和 Pillow 足够重建运行包、执行静态校验。输出预览另需支持 C++17 的 g++ 和 DejaVu Sans Mono 字体。生成器会重写运行包和材质索引，手动编辑过的文件请先另存。

```sh
python3 -m pip install -r requirements.txt
python3 src/build.py
python3 tests/validate_pack.py
python3 tests/solid_check.py
python3 src/render.py all
unzip -t dist/chihaya_anon_mygo.zip
```

`src/model.py` 定义骨骼与几何，`src/paint.py` 绘制独立 UV 岛和边缘扩色，`src/parts.json` 记录材质与正面 UV 坐标，`src/motion.py` 改编动作，`src/rig_math.py` 计算变换。预览使用 `src/render.py` 与 `src/raster.cpp`。完整重建不需要联网下载游戏或模组。

默认校验也比对交付时的 Blockbench 工程及回写快照。修改模型后若仅测试运行包，可执行 `python3 tests/validate_pack.py --pack-only`。重建 Blockbench 工程用下列可选流程，会覆盖 `editable/` 及两个回写快照。需安装 Chromium 与 Playwright，最后一个参数为 Blockbench Web 5.2.4 本地程序目录，至少含 `index.html`、`css/setup.css`、`dist/bundle.js`。测试通过 Playwright 本地拦截读取，禁止访问外部网络。程序本体未随工程分发。

```sh
python3 -m pip install playwright==1.62.0
python3 tests/blockbench.py /path/to/blockbench-web
python3 tests/validate_pack.py
```

## 参考与授权

制作依据为委托方提供的四视图和随附任务书。公开仓库省略原始参考图。新模型根据图中轮廓按立方体重新构建，运行贴图逐面绘制。仓库的 MIT 许可证适用于本项目的原创生成与校验代码。角色、演出服设计及参考图权利归原权利方，同人模型供个人使用。

骨架与动作基于 YSM 2.6.5 官方 default 模板，其 `ysm.json` 和[官方模型制作说明](https://ysm.cfpa.team/wiki/tph2yetr/)标明 CC 0。仅这一部分沿用该授权。模板模型及动作贡献者包括哥斯拉、端木一动不动、甜粽子、星屑海螺、蓝玫瑰等。模组程序及第三方编辑器未打入交付文件。
