# :computer: 超星学习通自动化任务工具（改进版）

<p align="center">
    <a href="https://github.com/jiazhengfu912-lang/chaoxing" target="_blank" style="margin-right: 20px; font-style: normal; text-decoration: none;">
        <img src="https://img.shields.io/github/stars/jiazhengfu912-lang/chaoxing" alt="Github Stars" />
    </a>
    <a href="https://github.com/jiazhengfu912-lang/chaoxing" target="_blank" style="margin-right: 20px; font-style: normal; text-decoration: none;">
        <img src="https://img.shields.io/github/forks/jiazhengfu912-lang/chaoxing" alt="Github Forks" />
    </a>
    <a href="https://github.com/jiazhengfu912-lang/chaoxing" target="_blank" style="margin-right: 20px; font-style: normal; text-decoration: none;">
        <img src="https://img.shields.io/github/languages/code-size/jiazhengfu912-lang/chaoxing" alt="Code-size" />
    </a>
    <a href="LICENSE" target="_blank" style="margin-right: 20px; font-style: normal; text-decoration: none;">
        <img src="https://img.shields.io/github/license/jiazhengfu912-lang/chaoxing" alt="License" />
    </a>
    <a href="https://github.com/jiazhengfu912-lang/chaoxing/actions/workflows/ci.yml" target="_blank" style="font-style: normal; text-decoration: none;">
        <img src="https://github.com/jiazhengfu912-lang/chaoxing/actions/workflows/ci.yml/badge.svg" alt="CI" />
    </a>
</p>

> [!IMPORTANT]
> 本仓库基于 Samueli924 的 [chaoxing](https://github.com/Samueli924/chaoxing) 项目进行改进，基础版本为上游 `main` 分支提交 [`20d7070`](https://github.com/Samueli924/chaoxing/commit/20d7070c927dec40c50f809083b26d76052e7f50)。本仓库是独立维护的改进版，不代表上游项目的官方版本。

## :books: 项目作用

这是一个使用 Python 编写的超星学习通命令行自动化工具。程序登录后读取课程和章节任务卡，并通过现有处理流程完成视频、音频、直播、文档、阅读和作业等任务点；同时保留题库、通知、未开放章节处理和章节学习次数等上游功能。

## :open_file_folder: 仓库结构

- `api/`、`main.py`：共享登录、任务解析和执行逻辑。
- `webapp/`、`app.py`、`serve.py`：多用户 WebUI、管理员后台和定时任务。
- `solo*.py`、`build_windows.ps1`、`ChaoxingSolo.spec`：Windows 单人桌面版。
- `tests/`：不连接真实学习通账号的回归测试。
- `deploy/`、`scripts/`：服务器部署与维护脚本。

开发、测试和提交要求见 [CONTRIBUTING.md](CONTRIBUTING.md)，安全问题处理方式见 [SECURITY.md](SECURITY.md)。

## :sparkles: 本改进版新增内容

1. **单任务或多任务自由选择**：无参数启动并登录成功后，可选择一次只处理一个章节，或按指定并发数同时处理多个章节。
2. **原速或倍速自由选择**：可使用原速，也可设置 `1.0–2.0` 倍速；选择的速度会传递给视频、音频和直播处理。
3. **完成章节再次复核任务卡**：不再仅依据目录页的“已完成”状态跳过章节，避免 PPT 已完成但同章节视频尚未观看时发生漏刷。
4. **显示视频观看状态**：复核时明确输出“视频已观看”或“视频未观看，将开始观看”。
5. **修复无 `job` 字段视频被跳过**：未完成视频即使没有 `job` 字段，也会继续进入视频任务处理流程。
6. **增加无网络回归测试**：覆盖运行模式、并发数量、速度传递、混合 PPT/视频章节和无 `job` 字段视频等场景。

## :point_up: 上游更新记录
20241021更新通知： 感谢[sz134055](https://github.com/sz134055)提交代码[PR #360](https://github.com/Samueli924/chaoxing/pull/360)，**添加了对题库答题的支持**

## WebUI 多用户版（直接运行）

项目提供 Flask WebUI、SQLite 本地数据库与管理员后台，不依赖宝塔。普通用户的配置、Cookie、任务和日志相互隔离，管理员可以管理用户和全局任务。

当前 WebUI 功能包括：

- 自动读取课程列表，按课程名、教师、课程 ID 和班级选择课程；也保留手工填写课程 ID 的能力。
- 用户任务列表支持状态筛选、分页、结构化运行摘要、实时日志、停止、失败重试。
- 管理员支持用户搜索、角色和启用状态管理、配置状态查看、密码重置、全局任务筛选与停止、审计日志。
- 用户配置使用 Fernet 加密，密码使用哈希保存；任务使用独立工作目录和子进程，敏感配置在任务结束后清理。
- 内置 CSRF 防护、登录限流、权限隔离、健康检查接口 `/healthz`、HTTP 安全响应头和后台非交互模式。
- 管理员可以生成限次数、限有效期的邀请码；邀请码只保存哈希，注册后立即消耗次数，可随时撤销。
- 管理员可以停止、清理日志、批量清理历史日志和删除已结束任务；删除前会校验路径只位于用户数据目录。
- 每个用户默认保存 1 个配置档案并默认运行 1 个活动任务；管理员可按用户调整两项数量，不设系统上限。
- 每个任务明确绑定一个配置档案并保留启动快照。
- 管理员可以查看用户配置数量、配置档案、档案任务数和用户活动任务配额，并在无活动任务时停用档案。
- 每个配置档案可配置多个每日运行时段（例如 `14:00-15:00`、`17:00-17:30`）；时段固定按北京时间（Asia/Shanghai，UTC+8）计算，不受服务器本地时区影响。时段内每天仅自动启动一次，重启服务不会重复启动已触发的时段。
- 每个任务有独立环境 ID、工作目录、Cookie 文件、缓存目录、临时目录和进程；任务结束自动清理敏感运行文件。
- 课程发现使用独立请求会话，不写入公共 `cookies.txt`，避免多用户之间串号。
- 该项目是 Python HTTP 客户端，不运行浏览器，因此不存在 Canvas、WebGL、WebGPU、屏幕或硬件指纹。程序不会伪造这些浏览器指纹；隔离重点是 Cookie、Session、UA、缓存和文件环境。

推荐 Ubuntu/Debian 服务器使用 Python 3.11-3.13。先安装系统组件：

```bash
apt update
apt install -y python3 python3-venv python3-pip tmux unzip
```

解压后进入项目目录，只需执行：

```bash
chmod +x install.sh start.sh stop.sh status.sh logs.sh
./install.sh
./start.sh
```

`install.sh` 会创建虚拟环境并交互询问管理员账号、密码和端口，同时自动生成 Session 与 Fernet 密钥。首次成功启动后，管理员明文初始密码会自动从 `.env` 删除。

默认访问地址为 `http://服务器IP:8000`。服务器安全组或防火墙需放行所选端口。

常用管理命令：

```bash
./status.sh                         # 查看运行状态
./logs.sh                           # 实时查看日志
./stop.sh                           # 停止服务
./start.sh                          # 启动服务
tmux attach -t chaoxing-webui      # 进入后台控制台，Ctrl+B 后按 D 退出
```

也可以不使用 tmux，直接前台运行：

```bash
./venv/bin/python serve.py
```

`.env` 和 `var/` 包含密钥、数据库及用户配置，应限制权限并定期备份。部署 HTTPS 反向代理后，可将 `.env` 中的 `CHAOXING_COOKIE_SECURE` 改为 `1`；直接通过 HTTP 或 IP 访问时必须保持为 `0`。

命令行模式仍可按下文方式使用。

## :books: 使用方法

### 源码运行（Python 3.11-3.13）

1. clone 项目至本地

```bash
git clone --depth=1 https://github.com/jiazhengfu912-lang/chaoxing.git
cd chaoxing
```

2. 安装依赖

```bash
pip install -r requirements.txt
```

`setup.py` 是 WebUI 部署时生成 `.env` 的交互式配置工具，不应通过 `pip install .` 执行。

3. (可选直接运行)

```bash
python main.py
```

#### 无参数启动的交互选择

无参数运行时，登录成功后会依次询问任务执行方式、播放速度和视频处理方式：

- 单任务：一次只处理一个章节。
- 多任务：输入同时处理的章节数，直接回车默认使用 4 个章节。
- 倍速播放：选择启用后输入 1.0 到 2.0 之间的播放速度；不启用时使用原速 1.0。
- 正常模式：只处理未完成视频，并从服务器记录的历史进度续播。
- 全部重看：忽略视频的已完成状态和历史进度，识别所有视频并从 0 秒完整观看；文档、作业等其他已完成任务不会重复处理。

对于要求累计有效观看时长的课程，建议选择单任务、原速和全部重看。程序可以保证重新顺序上报所有视频，但最终累计时长仍以学习通服务器记录为准。

使用配置文件或命令行参数时不会弹出这些选择，可用于无人值守运行：`jobs = 1` 为单任务，`jobs >= 2` 为多任务；`speed = 1` 为原速，`speed > 1` 为倍速；`video_mode = normal` 为正常模式，`video_mode = replay_all` 为全部重看模式。

4. (可选配置文件运行)

> 复制config_template.ini文件为config.ini文件，修改文件内的账号密码内容

```bash
python main.py -c config.ini
```

5. (可选命令行运行)

```bash
python main.py -u 手机号 -p 密码 -l 课程ID1,课程ID2,课程ID3...(可选) -j 1 -s 1.5 --video-mode [normal|replay_all] -a [retry|ask|continue](可选)
```

其中 `-j 1` 表示单任务，`-j 2` 及以上表示多任务；`-s 1` 为原速，`-s <1.0-2.0>` 可设置播放倍速；`--video-mode replay_all` 表示所有视频从头完整观看，默认值 `normal` 保持正常续播逻辑。

可选 `--force-video-time`（或 `[common] force_video_time = true`）采用 #650 的完整音视频模式：从 0 秒起始心跳开始重新处理已完成音视频，保留任务点完成确认和有界重试；非音视频、直播和作业不会因此重做。Web 配置页及桌面单人配置页均有对应开关。此模式不包含上游 PR 的章节阅读/计次改动，也不能保证服务器累计的有效时长。

> Tips:
> 如果已安装低版本 Python 推荐使用 `uv` 运行：

```bash
uv run --python 3.13 main.py
```

使用配置文件运行 ：
```bash
uv run --python 3.13 main.py -c config.ini
```

### Windows 单人桌面版
可在 Windows 上自行生成带桌面 UI 的单人 EXE。该版本不启动 Flask 后台、不包含多用户或配置档案管理；配置文件固定为 EXE 同目录的 `config.ini`，单配置、单人运行：

```powershell
.\build_windows.ps1
```

构建需要支持 Tk 的 Windows Python 和网络连接以安装 PyInstaller。首次运行 `dist\ChaoxingSolo.exe` 时，会在 EXE 同目录生成 `config.ini` 并打开桌面窗口；在“单人配置”页填写账号或 Cookie，点击“读取课程”登录并加载课程后可多选回填课程 ID，再设置运行参数并启动/停止任务。桌面单人版不带定时任务、多用户或多配置档案；若要选择全部课程，课程 ID 填 `all`；无匹配课程 ID 会报错，不再静默处理全部课程。可选的“完整累积音视频时长”模式会从头处理已完成音视频；学习通是否累计和标记完成仍以服务端响应为准。

“AI 答题”页可选 `AI`（兼容 Chat Completions 的基础 Endpoint、API Key、模型 ID、可选 HTTP 代理）或 `SiliconFlow`（完整请求地址、专用 API Key、模型 ID），复用项目原有章节检测答题引擎。所有桌面配置选项均有行内说明；长页面可滚动，保存按钮固定可见。点击“测试 AI 连接”可独立测试模型，不需要先登录学习通；测试最多等待 90 秒，可能消耗服务商额度，连接成功不代表答题正确。默认关闭答题和自动提交，旧配置不会被擅自启用；已有非 AI 题库及自定义配置会保留，桌面不支持终端手动答题。

可配置启动连接检查、自动提交、最低覆盖率、题目查询间隔和 API 最小请求间隔。不启用自动提交时，仅保存找到的答案，需自行核对和提交；启用后按现有题库逻辑提交，解锁章节的重试可能忽略覆盖率阈值。覆盖率是找到答案的比例，不是正确率；AI 可能答错。启动检查失败时，现有任务仍继续并在日志中提示。题目和选项会发送给你配置的 AI 服务，请遵守学校和平台规则。密码、Cookie、API Key 在界面遮罩显示，但在 EXE 同目录的 `config.ini` 中明文存储，请勿分享配置文件。

桌面端已对齐网页端除账号体系、多配置档案与定时任务以外的配置项：任务 User-Agent、失败重试间隔、增加章节学习次数与目标次数、任务完成通知（ServerChan / Qmsg / Bark / Telegram）、判断题正确/错误词表，以及第三方题库（言溪、LIKE、TikuAdapter、GO题）。配置保存时只写出上述已知字段，自动丢弃历史遗留键、配置档案字段与 `[schedule]`，因此 `config.ini` 保持精简；通知段在未配置时不会写入。运行页下方提供最近 50 次任务历史，任务日志不再随窗口关闭删除，而是归档到 EXE 同目录的 `logs\`，可查看或再次运行。

“重看已完成音视频并累积完整时长”是一个显式开关：勾选后即使 `video_mode = normal`，已看完的音视频也会从 0 秒重播；启动前会弹窗确认。只想续播未完成视频时请取消勾选。该行为来自上游 #650 的完整时长模式，不是续播失效。

1. 从上游项目 Releases 下载 exe 文件
2. (可选直接运行) 双击运行即可
3. (可选配置文件运行) 下载config_template.ini文件保存为config.ini文件，修改文件内的账号密码内容, 执行 `./chaoxing.exe -c config.ini`
4. (可选命令行运行)`./chaoxing.exe -u "手机号" -p "密码" -l 课程ID1,课程ID2,课程ID3...(可选) -a [retry|ask|continue](可选)`

### Docker运行
1. 构建Docker镜像
   ```bash
   docker build -t chaoxing .
   ```

2. 运行Docker容器
   ```bash
   # 直接运行（将使用默认配置模板）
   docker run -it chaoxing

   # 使用自定义配置文件运行
   docker run -it -v /本地路径/config.ini:/config/config.ini chaoxing
   ```

3. 配置说明
   - Docker版本默认使用挂载到 `/config/config.ini` 的配置文件
   - 首次运行时，会自动将 `config_template.ini` 复制到该位置作为模板
   - 可以将本地编辑好的配置文件挂载到容器中，按照上述示例命令操作

### 题库配置说明

在你的配置文件中找到`[tiku]`，按照注释填写想要使用的题库名（即`provider`，大小写要一致），并填写必要信息，如token，然后在启动时添加`-c [你的配置文件路径]`即可。

题库会默认使用根目录下的`config.ini`文件中的配置，所以你可以复制配置模板（参照前面的说明）命名为`config.ini`，并只配置题库项`[tiku]`，这样即使你不填写账号之类的信息，不使用`-c`参数指定配置文件，题库也会根据这个配置文件自动配置并启用。

对于那些有章节检测且任务点需要解锁的课程，必须配置题库。

**提交模式与答题**
不配置题库（既不提供配置文件，也没有放置默认配置文件`config.ini`或填写要使用的题库）视为不使用题库，对于章节检测等需要答题的任务会自动跳过。
题库覆盖率：搜到的题目占总题目的比例
提交模式`submit`值为

- `true`：会答完题，达到题库题目覆盖率提交，没达到只保存，**正确率不做保证**。
- `false`：会答题，但是不会提交，仅保存搜到答案的，随后你可以自行前往学习通查看、修改、提交。**任何填写不正确的`submit`值会被视为`false`**

> 题库名即`answer.py`模块中根据`Tiku`类实现的具体题库类，例如`TikuYanxi`（言溪题库），在填写时，请务必保持大小写一致。

### 已关闭任务点处理配置说明

在配置文件的 `[common]` 部分，可以通过 `notopen_action` 选项配置遇到已关闭任务点时的处理方式:

- `retry` (默认): 遇到关闭的任务点时尝试重新完成上一个任务点，如果连续重试 3 次仍然失败 (或未配置题库及自动提交) 则停止
- `ask`: 遇到关闭的任务点时询问用户是否继续。选择继续后会自动跳过连续的关闭任务点，直到遇到开放的任务点
- `continue`: 自动跳过所有关闭的任务点，继续检查和完成后续任务点

也可以通过命令行参数 `-a` 或 `--notopen-action` 指定处理方式，例如：

```bash
python main.py -a ask  # 使用询问模式
```

### 章节学习次数配置说明

在配置文件的 `[common]` 部分，可以通过下面两个选项控制章节学习次数功能：

- `add_learning_count = false`：是否在完成刷课任务后，继续对课程章节执行学习次数增加
- `target_count = 100`：章节学习次数的目标总次数，程序会轮询课程章节直到达到该次数

当前实现会先完成所选课程的任务点，再统一执行章节学习次数增加流程。如果开启了 `add_learning_count`，它会作为刷课完成后的追加步骤执行，而不是独立模式。

**外部通知配置说明**

这功能会在所有课程学习任务结束后，或是程序出现错误时，使用外部通知服务推送消息告知你（~~有用但不多~~）

与题库配置类似，不填写视为不使用，按照注释填写想要使用的外部通知服务（也是`provider`，大小写要一致），并填写必要的`url`

## :test_tube: 测试

测试不需要连接超星平台：

```powershell
python -m unittest discover -s tests -v
```

当前测试覆盖单/多任务调度、播放速度传递、交互输入校验，以及混合 PPT/视频章节的复核与漏刷回归场景。真实平台登录和学习效果仍需使用者以自己的账号在本机验收。

## :heart: 上游项目与贡献者

本独立源码仓库从当前改进版源码快照重新初始化，不附带上游提交历史。以下统计和贡献者列表来自原项目 [Samueli924/chaoxing](https://github.com/Samueli924/chaoxing)，感谢原作者及所有上游贡献者。

![Alt](https://repobeats.axiom.co/api/embed/d3931e84b4b2f17cbe60cafedb38114bdf9931cb.svg "Repobeats analytics image")

<a style="margin-top: 15px" href="https://github.com/Samueli924/chaoxing/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=Samueli924/chaoxing" />
</a>

## :warning: 免责声明
- 本仓库基于采用 GPL-3.0 的上游源码，并继续按 [GPL-3.0 License](LICENSE) 发布。分发本项目或衍生版本时，请遵守许可证并保留相应的许可证与源码义务。
- 本代码仅用于学习、研究和技术交流。使用者应遵守所在地区法律法规、平台服务条款和学校相关规定。
- 他人或组织使用本代码进行的任何**违法行为**与本人无关
