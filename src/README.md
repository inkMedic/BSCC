# BCCE 源码

这里保存 BCCE 的引擎、脚本与资源源代码。目录和模块名沿用 Ballistica 技术结构，社区负责本仓库功能的适配与维护。

- [assets/ba_data/python](assets/ba_data/python)：玩法、界面与客户端 Python 代码；社区服务接口主要在 `baplus/_community*.py`。
- [ballistica](ballistica)：原生引擎；社区 Plus 入口为 `plus/community_plus.cc`。
- [assets](assets)：脚本、模型、纹理等资源源文件。
- [codegen](codegen)：用于生成源代码的输入。
- [resources](resources)：图标、启动画面等平台资源。
- [external](external)：第三方代码，保留各自许可证。

参与修改前阅读[贡献指南](../CONTRIBUTING.md)。社区客户端、后端与验收说明见[社区文档](../docs/community/README.md)。
