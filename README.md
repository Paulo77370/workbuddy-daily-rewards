# workbuddy-daily-rewards

一个面向 [WorkBuddy](https://www.workbuddy.cn/) 的开源 Skill：通过 **官方客户端界面与官方网页 UI** 自动完成每日两项成长任务——**Buddy 加油站签到领礼包** 与 **成长计划「派猫猫旅行」**。

> 不逆向接口、不读取 Cookie/Token、不修改客户端文件，只做你在客户端和网页上手动也会做的操作。

## 功能特性

- **派猫猫旅行**（官方成长中心网页 `https://www.workbuddy.cn/profile/growth-center`）
  - 自动识别三种状态：`空闲可派出` / `旅行中（倒计时）` / `已到达可领回`。
  - 派出时自动遵守稀有度优先级：`UR > SSR > SR > R`（若只有 1 只已解锁 Buddy 则直接使用）。
  - 派出后二次复核页面倒计时，并自动计算预计回程（可领积分）时间。
- **Buddy 加油站**（客户端左下角头像 → `Buddy加油站` → 头像上方气泡卡片）
  - 幂等判断：按钮显示「今日已领取」则直接跳过；显示可领取才点击。
  - 每次点击前先 DPI 感知截屏并由模型视觉核对坐标，避免高分屏坐标偏移与误点。
  - 领取后截图复核按钮变为已领取态。
- **安全与隐私设计**
  - 不直接请求任何内部接口；不读取、不打印、不保存 Cookie、Token 或 `Local Storage` 凭证。
  - 不开启盲盒、不抽奖、不补签、不代做非目标活动任务。
  - 积分值与有效期一律读取当天客户端/网页显示，不写死数字。
- **清晰汇报**
  - 仅当本次产生了新的领取或派出动作时，输出一行汇总（日期、签到结果、连续天数、本次到账积分、当前余额、猫猫状态与预计可领时间）。
  - 无新动作保持静默；失败时给出具体原因（客户端未启动 / 网页端未登录 / 活动未开启 / 复核失败等）。

## 目录结构

```text
workbuddy-daily-rewards/
├── SKILL.md                                  # Skill 主说明与执行流程（含标准 frontmatter）
├── scripts/
│   ├── wb_client_ui.py                       # Windows DPI 感知屏幕截屏/点击辅助（ctypes + Pillow）
│   └── eta.py                                # 倒计时 HH:MM:SS -> 本地预计可领时间计算
├── references/
│   └── state-and-troubleshooting.md          # 状态标签表、Cookie 隔离与 DPI 踩坑排障
├── README.md
├── LICENSE                                   # MIT License
└── .gitignore
```

## 安装

### 前置条件

1. Windows 桌面版 **WorkBuddy 客户端**已启动并处于登录状态。
2. WorkBuddy 的 Python 环境（内置 Pillow）可用；或自行 `pip install Pillow`。
3. 安装并启用 WorkBuddy 的 **Browser Use** 能力（设置 → Agent → Browser Control）。
   - **重要**：由于 WorkBuddy 内置浏览器（In-App Browser）与桌面客户端 Cookie 隔离，直接打开成长中心可能跳转登录页。
   - 推荐使用已安装 WorkBuddy 浏览器扩展、且已登录 `www.workbuddy.cn` 的外部浏览器（如 Microsoft Edge）。详见 [references/state-and-troubleshooting.md](references/state-and-troubleshooting.md)。

### 方式一：本地目录安装（推荐调试）

克隆仓库并将整个目录复制到用户级 Skill 目录：

```bash
git clone https://github.com/Paulo77370/workbuddy-daily-rewards.git
# Windows PowerShell / Git Bash 示例
cp -r workbuddy-daily-rewards ~/.workbuddy/skills/workbuddy-daily-rewards
```

或在工作区级别使用：复制到 `<项目目录>/.workbuddy/skills/workbuddy-daily-rewards`。

### 方式二：打包 zip 分发

使用 WorkBuddy 内置 `skill-creator` 的打包脚本校验并生成 zip：

```bash
python package_skill.py workbuddy-daily-rewards ./dist
```

## 使用方法

在 WorkBuddy 对话框中直接输入：

- `执行 WorkBuddy 每日积分任务：Buddy 加油站签到 + 派猫猫旅行`
- `/workbuddy-daily-rewards`

### 配置每日定时任务

在 WorkBuddy 中让它创建自动化（automation）时，提示词可以简写为：

> 使用 `workbuddy-daily-rewards` 技能执行 Buddy 加油站签到与派猫猫旅行。严格遵守幂等与复核规则；仅在有新的领取或派出动作时汇报一行结果，已全部完成则保持静默；失败时说明具体原因并提醒我手动确认。

设置每天固定时间（如每天 08:04）循环运行即可。

## 工作原理与边界说明

- **Buddy 加油站**目前只存在于桌面客户端左下角头像菜单的运营气泡中（官方网页个人中心没有同名的「今日礼包」页面）。Windows 版 Computer Use 插件默认只允许操作隔离会话桌面，因此本 Skill 通过 Python `ctypes` 在**可见的官方客户端窗口**上做少量精确点击（约 2～3 次），每次点击前都截屏核对。
- **派猫猫旅行**直接在官方网页上用 DOM 点击完成，精确且易复核；这也是首选 Edge 等已登录浏览器的原因。
- 定时任务触发时若有几次客户端窗口单击，可能会短暂占用鼠标光标；建议设置在空闲时段（如早晨）。

## 免责声明

- 本项目为社区开源工具，与腾讯 WorkBuddy 官方无隶属关系。
- 请仅用于本人账号的日常便捷领取，遵守平台用户协议与活动规则。活动规则、奖励额度、有效期及入口位置可能随时由官方调整，一切以客户端/官方页面实时显示为准。

## License

[MIT](LICENSE)
