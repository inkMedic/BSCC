# BCCE Core 功能集

`core` 提供引擎启动所需的基本状态和能力。它不对应单独的 Python 模块，在 C++ 中通过 `Import()` 分配或返回实例。
在单体构建中，`core` 负责引导 Python 环境，因此不能依赖尚未启动的 Python 导入机制完成自身初始化。
