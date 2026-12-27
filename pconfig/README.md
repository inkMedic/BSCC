# BCCE 项目配置

本目录保存社区项目的构建与工具配置。字段和部分包名沿用 Ballistica，以保持工具兼容。

- [projectconfig.json](projectconfig.json)：构建工具读取的项目级配置。
- [spinoffconfig.py](spinoffconfig.py)：继承与派生项目的配置。
- [featuresets](featuresets/)：引擎功能集定义。
- [toolconfigsrc](toolconfigsrc/)：开发工具配置模板。
- `localconfig.json`：仅适用于本机的可选配置，不应提交到仓库。

修改版本、平台或发行配置时，更新相关[构建说明](../docs/README.md)并记录实际验证结果。
