# BCCE 社区后端

本目录是由社区维护的账号、服务器目录、联机准备与进度服务，基于 FastAPI、PostgreSQL 和 Redis，与本仓库客户端配套演进。

开发与部署见[运维说明](../docs/community/operations.md)，接口见[协议](../docs/community/protocol.md)，已验证范围见[验收记录](../docs/community/acceptance.md)。

## 开发入口

使用 Python 3.13，安装 `requirements.lock`，生成随机 `COMMUNITY_SECRET`，在 `.env` 中配置专用数据库与 Redis，执行 `alembic upgrade head` 后启动：

```bash
uvicorn community_backend.app:create_app --factory --workers 1
```

通过 `python -m community_backend.cli create-server --name NAME` 创建服务器凭据。玩家令牌不能充当服务器凭据。运行后可在 `/docs` 查看 OpenAPI 文档。

## 社区功能

- 钱包、商品、档案升级与月度联赛见[成长系统](../docs/community/progression.md)。测试购买需显式启用 `COMMUNITY_TEST_PURCHASES_ENABLED=1`，默认关闭。
- 免费合作锦标赛、客户端上报成绩及奖励边界见[锦标赛说明](../docs/community/tournaments.md)。
- 轮换活动、奖励结算、四槽宝箱栏、溢出收件箱与事务开箱见[奖励说明](../docs/community/rewards.md)。
- `COMMUNITY_TOURNAMENT_PERIOD_SECONDS` 默认值为 21600，内网脚本使用 900。

数据库需应用到当前迁移头；历史说明中的单个迁移编号不能替代 `alembic upgrade head`。修改接口、迁移或部署步骤时同步更新文档与必要测试。参与方式见[贡献指南](../CONTRIBUTING.md)。
