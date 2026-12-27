# BCCE · 炸弹小分队中文社区版

**BCCE（BombSquad Chinese Community Edition）** 致力于成为由中文社区共同维护、持续跟进的炸弹小分队。社区负责客户端、玩法、中文内容、账号与联机服务、构建发行和文档。玩家反馈、内容创作、测试和开发都属于项目建设。

项目基于 [Ballistica](https://github.com/efroemling/ballistica) 开发。上游引擎更新是技术来源之一；是否引入以及如何适配，由社区结合 BCCE 的兼容性和实际体验评估。
当前代码托管于 [inkMedic/BSCC](https://github.com/inkMedic/BSCC)，地址中的历史名称不影响项目统一使用 BCCE。

## 项目方向与当前状态

我们希望中文社区能够持续维护完整的游戏体验，而不只是翻译界面或打包上游版本。以下是仓库已有的开发入口，实际可用性以对应平台的构建和验收记录为准；社区自主维护的目标不代表所有依赖都已替换或所有功能都已验收。

| 内容 | 入口 |
| --- | --- |
| 社区客户端与原生 Plus | [Python](src/assets/ba_data/python/baplus/)、[原生实现](src/ballistica/plus/community_plus.cc) |
| 账号、服务器目录、联机准备与进度后端 | [community-backend](community-backend/) |
| Android 工程与构建 | [工程](ballisticakit-android/)、[构建说明](docs/android-community-build.md) |
| iOS 工程与构建 | [工程](ballisticakit-ios/)、[构建与真机验收](docs/ios-community-build.md) |
| 社区服务、功能与验收记录 | [社区文档](docs/community/README.md) |
| 引擎、脚本与资源 | [源码导航](src/README.md) |

## 社区共同维护

- 玩家：报告问题、提供复现步骤，参与设备测试和体验反馈。
- 内容创作者：完善中文文本、玩法说明、地图与活动内容，并注明资源来源和授权。
- 开发者：维护客户端、引擎适配、社区后端和工具，为修改补充必要的验证。
- 文档与发行参与者：更新入门说明和构建步骤，记录版本变化、已知问题和验收结果。

通过本仓库的 [Issues](https://github.com/inkMedic/BSCC/issues) 和 [Pull Requests](https://github.com/inkMedic/BSCC/pulls) 讨论与跟进。
参与方式见[贡献指南](CONTRIBUTING.md)，维护原则见[社区维护约定](docs/community/maintenance.md)。

## 构建与发行

移动端请从 [Android](docs/android-community-build.md) 和 [iOS](docs/ios-community-build.md) 构建说明开始。
当前 `v*` 标签会触发 GitHub Actions 的发行流程，具体平台和产物以[工作流](.github/workflows/release.yml)及其运行结果为准。
iOS 云端产物默认未签名，Android 社区云端产物为 ARM64 Debug APK；签名、真机启动和真实联机仍需单独验证。

BCCE 变更见 [CHANGELOG_COMMUNITY.md](CHANGELOG_COMMUNITY.md)。文档导航见 [docs/README.md](docs/README.md)。

## 上游、署名与许可

BCCE 是独立维护的社区项目。同步上游时需要评估协议、资源、脚本 API、Plus 接口和平台宿主的兼容性，并更新相关设计及验收记录。
继承的引擎版本历史保留在 [CHANGELOG.md](CHANGELOG.md)，贡献者与来源见 [CONTRIBUTORS.md](CONTRIBUTORS.md)。

代码许可见 [LICENSE](LICENSE) 及各目录说明。保留上游及第三方署名和许可，新增资源应注明来源与授权；不得将未获授权的官方资源、预构建库或完整商业发行包作为社区内容重新分发。
