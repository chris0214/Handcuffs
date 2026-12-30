# 手铐与脚镣模型集 · Handcuffs & Leg Irons for Blender

![银色双轴板铐 / Silver double-hinged handcuffs](展示图/cover.png)

17 款带骨骼的 Blender 道具，可用于摆姿和关键帧动画。双轴板铐可折叠 180°，部分链式款可以调节链长。

17 rigged Blender props for posing and keyframe animation. The hinged cuffs fold 180°, and selected models have adjustable chain lengths.

[下载合集 / Download ZIP](https://github.com/chris0214/Handcuffs/archive/refs/heads/physics/14-walk.zip) · [全部预览 / All previews](展示图/collection.jpg)

[手铐 / Handcuffs × 7](手铐/) · [脚镣 / Leg irons × 5](脚镣/) · [手脚连镣 / Linked sets × 5](手脚连镣/)

## 14 号行走碰撞试用版 / Walking contact demo

此分支仅更新 [14 号](手脚连镣/14%20板式手脚连镣标准版/)。打开工程按空格，直接回放 151 帧行走动作。包含道具和碰撞替身，不含角色。换动作时请按同目录的《骨骼操作说明》替换四个佩戴目标的动画和六个附加碰撞体，再重新烘焙。只计算简化的肢体和水平地面，服装与场景网格不会自动参与。

This branch updates #14 only. Open the file and press Space for a 151-frame walk. The scene includes the prop and proxy guides, with no character assets. Replace the four guide tracks and six extra colliders before rebaking. Contact uses capsules and a level floor. Clothing and arbitrary scene meshes are not detected automatically.

## 快速开始 / Quick start

完整解压，打开 `模型一览.html` 选款，在 Blender 姿态模式下操作。需要中文面板时，请先检查脚本，再按各款说明载入。物理链请从第 1 帧播放。

Extract the full archive and open `模型一览.html` to browse. Open a `.blend` file in Pose Mode. Review the optional scripts before loading the Chinese control panels. Start chain simulations at frame 1.

验证版本 / Tested with Blender 4.5.11 (01, 04) · Blender 5.3.1 (其余 / all others)

<details>
<summary>逐款选用说明（中文） / Model guide in Chinese</summary>

## 手铐

| 款式 | 推荐先打开 | 选用提示 |
| --- | --- | --- |
| [01 中式筒铐](%E6%89%8B%E9%93%90/01%20%E4%B8%AD%E5%BC%8F%E7%AD%92%E9%93%90/) | `中式筒铐正面版.blend` | 正面版适合摆姿势，也可选斜放版。 |
| [02 一〇〇型手铐](%E6%89%8B%E9%93%90/02%20%E4%B8%80%E3%80%87%E3%80%87%E5%9E%8B%E6%89%8B%E9%93%90/) | `一〇〇型手铐.blend` | 用 Grip 移动，Bow 开合，Turn 翻转。 |
| [03 四色链铐](%E6%89%8B%E9%93%90/03%20%E5%9B%9B%E8%89%B2%E9%93%BE%E9%93%90/) | `四色链铐.blend` | 在同一份工程里切换四种配色。 |
| [04 银色双轴板铐](%E6%89%8B%E9%93%90/04%20%E9%93%B6%E8%89%B2%E5%8F%8C%E8%BD%B4%E6%9D%BF%E9%93%90/) | `双轴板铐佩戴版.blend` | 佩戴版用于动画，摄影棚版带示范。改倒角请选可编辑版。 |
| [06 三排齿手铐精修版](%E6%89%8B%E9%93%90/06%20%E4%B8%89%E6%8E%92%E9%BD%BF%E6%89%8B%E9%93%90%E7%B2%BE%E4%BF%AE%E7%89%88/) | `三排齿手铐精修版.blend` | 保留精修版，预览含齿面和夹板特写。 |
| [08 日式黑铝链铐](%E6%89%8B%E9%93%90/08%20%E6%97%A5%E5%BC%8F%E9%BB%91%E9%93%9D%E9%93%BE%E9%93%90/) | `日式黑铝链铐.blend` | 主工程用来做动画。调回摆和佩戴跟随请进物理版 V2。 |
| [09 日式黑钢链铐](%E6%89%8B%E9%93%90/09%20%E6%97%A5%E5%BC%8F%E9%BB%91%E9%92%A2%E9%93%BE%E9%93%90/) | `日式黑钢链铐.blend` | 主工程用于摆姿势，另附已录好的动画演示。 |

## 脚镣

| 款式 | 推荐先打开 | 选用提示 |
| --- | --- | --- |
| [05 轻型脚镣](%E8%84%9A%E9%95%A3/05%20%E8%BD%BB%E5%9E%8B%E8%84%9A%E9%95%A3/) | `链条脚镣.blend` | 链条、包胶钢缆和裸钢丝绳各有一份工程。 |
| [10 银色圆环脚镣](%E8%84%9A%E9%95%A3/10%20%E9%93%B6%E8%89%B2%E5%9C%86%E7%8E%AF%E8%84%9A%E9%95%A3/) | `银色圆环脚镣.blend` | 银色圆环配短链，可分别开合两侧。 |
| [11 银色圆环长链脚镣](%E8%84%9A%E9%95%A3/11%20%E9%93%B6%E8%89%B2%E5%9C%86%E7%8E%AF%E9%95%BF%E9%93%BE%E8%84%9A%E9%95%A3/) | `银色圆环长链脚镣.blend` | 圆环长链款，可调整脚间链长。 |
| [12 黑色双短柱脚镣](%E8%84%9A%E9%95%A3/12%20%E9%BB%91%E8%89%B2%E5%8F%8C%E7%9F%AD%E6%9F%B1%E8%84%9A%E9%95%A3/) | `黑色双短柱脚镣.blend` | 双短柱锁座，可分别开合两侧。 |
| [13 黑色双短柱长链脚镣](%E8%84%9A%E9%95%A3/13%20%E9%BB%91%E8%89%B2%E5%8F%8C%E7%9F%AD%E6%9F%B1%E9%95%BF%E9%93%BE%E8%84%9A%E9%95%A3/) | `黑色双短柱长链脚镣.blend` | 双短柱长链款，可调整脚间链长。 |

## 手脚连镣

| 款式 | 推荐先打开 | 选用提示 |
| --- | --- | --- |
| [14 板式手脚连镣标准版](%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3/14%20%E6%9D%BF%E5%BC%8F%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3%E6%A0%87%E5%87%86%E7%89%88/) | `板式手脚连镣标准版.blend` | 行走碰撞演示，可调整两段链长。 |
| [15 板式手脚连镣细中链版](%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3/15%20%E6%9D%BF%E5%BC%8F%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3%E7%BB%86%E4%B8%AD%E9%93%BE%E7%89%88/) | `板式手脚连镣细中链版.blend` | 板式铐体，细中链。可调整两段链长。 |
| [16 筒式手脚连镣标准版](%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3/16%20%E7%AD%92%E5%BC%8F%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3%E6%A0%87%E5%87%86%E7%89%88/) | `筒式手脚连镣标准版.blend` | 筒式锁座，标准中链。可调整两段链长。 |
| [17 筒式手脚连镣细中链版](%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3/17%20%E7%AD%92%E5%BC%8F%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3%E7%BB%86%E4%B8%AD%E9%93%BE%E7%89%88/) | `筒式手脚连镣细中链版.blend` | 筒式锁座，细中链。可调整两段链长。 |
| [18 板式手脚连镣制式外观版](%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3/18%20%E6%9D%BF%E5%BC%8F%E6%89%8B%E8%84%9A%E8%BF%9E%E9%95%A3%E5%88%B6%E5%BC%8F%E5%A4%96%E8%A7%82%E7%89%88/) | `板式手脚连镣制式外观版.blend` | 默认场景用于动画。另有平铺场景供渲染。 |

## 动画与使用范围

- 04 号用中央紫色 Fold 控制骨折叠，范围为 0° 到 180°。11、13 至 18 号可在面板里调链长，建议先调长度再做动画。
- 工程用于三维摆姿和动画。物理链受到帧率、起始位置和移动速度影响，制作前请先试播，定稿后再烘焙。18 号的手间短链余量较小，避免拉得过远。

</details>

## 使用许可 / License

[克里斯提亚娜 (chris0214)](https://github.com/chris0214) · [完整条款 / Full terms](LICENSE.md)

- 模型与预览 / Models and previews — [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)，署名、非商用。分享改版请注明修改。Credit the creator, link the license and note changes. Noncommercial use only.
- 配套脚本 / Scripts — [GPL-3.0-or-later](手铐/04%20银色双轴板铐/COPYING.txt)

非官方三维道具，面向数字创作，未提供实物制造图纸。  
Unofficial 3D props for digital art and animation. No manufacturing drawings are included.
