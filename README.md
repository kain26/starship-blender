# Starship V2 · Blender

An independent, editable reconstruction of the second-generation Starship upper stage, built in Blender with Python and Cycles.

![Aft flap and individual heat shield tiles](images/heat-shield.png)

按公开资料重建第二代星舰上面级。船体按米建模。你可以沿焊缝查看不锈钢筒段，放大隔热瓦的倒角和间隙，或选中四个翼面各自的铰链轴。

## 本地构建

需要 Blender 5.3.1，使用自带的 Python 和 Cycles。以下命令在仓库根目录执行。macOS 可将 `blender` 换成 `/Applications/Blender.app/Contents/MacOS/Blender`。

```sh
blender --background --factory-startup --python-exit-code 1 --python src/build.py
blender --background build/Starship-V2.blend --render-frame 1
```

打开 `build/Starship-V2.blend`，按空格播放 10 秒转台。第 1 帧为轨道视角，F12 可渲染当前帧。构建会更新 build 目录中的同名文件，请把手工修改的场景另存到其他位置。

[资料与估算](spec.md) · [构建手册](implement.md) · [进展](documentation.md)

## 许可与署名

本项目原创代码、模型与渲染采用 [MIT](LICENSE) 许可。反射环境取自 Blender 自带的 CC0 Studio HDRI，作者为 Greg Zaal / [Poly Haven](https://polyhaven.com/)。SpaceX 和 Starship 名称仅用于说明原型。本项目独立制作，与 SpaceX 无隶属关系。参考照片和商标归各自权利人。
