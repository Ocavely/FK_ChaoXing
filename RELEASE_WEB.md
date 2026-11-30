# 网页版发布包

此包来自当前本地项目源码，包含 WebUI、多用户管理、账号课程读取、每日运行时段配置、现有题库与 AI 配置，以及已适配的 PR #650 音视频模式。不包含桌面 EXE、桌面源码、真实账号配置、密钥、数据库、日志或虚拟环境。

## 新安装

推荐在 Ubuntu/Debian 使用 Python 3.11–3.13：

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip tmux unzip
unzip chaoxing-webui-*.zip -d web-release
cd web-release/chaoxing-webui-*/
chmod +x install.sh start.sh stop.sh status.sh logs.sh
./install.sh
./start.sh
```

安装时设置管理员账号、密码和端口。默认通过 `http://服务器IP:8000` 访问，并在防火墙中放行所选端口。安装依赖需要网络；此包不是离线 Python 环境。服务通过 Waitress 运行，健康检查为 `/healthz`。

在用户配置页配置账号或 Cookie，读取课程并选择任务；题库与 AI 设置沿用网页版现有配置。桌面版新增的专属 AI 标签页不属于本包。

## 时段与时区

每个配置档案可以设置多个每日时段，例如 `14:00-15:00`、`17:00-17:30`。调度固定按北京时间（Asia/Shanghai，UTC+8）判断，不受服务器本地时区影响；页面中的任务时间、启动时间和审计时间也统一转换为北京时间显示。时段当前表示“允许启动的窗口”，每个窗口每天成功启动一次；结束时间不强制停止已启动的任务。不要将其理解为严格的到点停止。

## 更新已有部署

1. 停止旧服务并备份整个部署目录，尤其是 `.env` 和 `var/`。
2. 更新包内代码、模板、静态资源和脚本，不覆盖原有 `.env`、`var/`、`venv/`。
3. 在原虚拟环境中执行 `./venv/bin/pip install -r requirements.txt`，再运行 `./start.sh`。
4. 验证登录、`/healthz` 和原有配置可读。遇到异常先停止服务，使用完整备份恢复代码与数据，不混用不同备份的数据库及加密密钥。

`.env` 中的 Fernet 密钥与用户配置配对，丢失后无法解密。不要公开 `.env`、数据库、Cookie、任务日志或配置文件。AI 调用可能收费，覆盖率不等于正确率。

## 校验与验证范围

压缩包旁的 `.sha256` 校验压缩包完整性；包内 `RELEASE_MANIFEST.json` 记录每个文件的 SHA256。发布时在本机解压并检查资源、运行回归测试和 HTTP 服务启动；发布验证结果另附 JSON 文件。

没有真实学习通账号或付费 AI 密钥参与发布验证。Windows 本机验证不代表已在 Linux 上实际完成安装；依赖下载和服务器防火墙需要在部署环境验证。
