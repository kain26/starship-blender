# 星舰上面级外观复刻

## 选型与来源

- [SpaceX 公布的尺寸和配置](https://new.spacex.com/vehicles/starship)给出上面级高 52 m、直径 9 m、三台海平面型和三台真空型发动机。采用名义钢壳直径，隔热瓦、外接件和翼面会越过钢壳表面。
- [SpaceX 第十一次试飞记录](https://www.spacex.com/launches/starship-flight-11)确认了第二代的时间范围。[Flight 7 外观报道](https://spaceflightnow.com/2025/01/04/spacex-to-attempt-first-payload-deployment-engine-reuse-during-starship-flight-7/)和 [Ringwatchers 前翼对比](https://ringwatchers.com/article/s33-nose)用于核对翼面朝向。
- [John Kraus 第十次试飞照片](https://www.johnkrausphotos.com/Galleries/Launches/Starship-Flight-10/i-BHn5ftT)与 [Ship 37 隔热瓦记录](https://ringwatchers.com/article/s37-tps)用于观察隔热层、接缝和外缘。参考[独立照片量测](https://github.com/spacecraft-models/starship/blob/main/dimensions.md)时，只借鉴相近的第二代与第三代外形特征。模型未复现某一艘飞行器的全部试验瓦片和损伤。

## 精度边界

鼻锥曲率、筒段间距、隔热瓦排布、翼面轮廓、铰链、舱门、管线与喷口外观按照片估算。瓦片数统计模型的几何块，包含裁剪片和镜像件。地球、云层、星空、光照和旋转速度为展示效果。范围仅涵盖上面级外观，未模拟助推器、推进系统内部、真实飞行轨迹、结构强度或再入热环境。

| 验收对象 | 通过条件 |
| --- | --- |
| 建模 | 钢壳半径 4.5 m，鼻尖高度 52 m，翼面有四个独立枢轴。隔热瓦可在编辑模式单块选取 |
| 尾部 | 仰视能区分三大三小六个开口，喷口可分别编辑 |
| 场景 | 保存后可独立打开，无缺失纹理。240 帧展示一圈，首尾无重复帧 |
| 交付 | 公开源码能重新构建场景，有全景和细节预览，可下载的原生场景与版本对应 |
