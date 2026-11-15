# 硬件插件验收记录

2026-11-14，两端运行版本为 `1.0.5-dev.plugins.20261114`。本记录区分自动化测试、真实 SDK 操作和人工按键确认；音频质量与双向语音不在本轮验收范围内。

## 部署与最终状态

| 环境 | 启用插件 | 通话设备 | 铃声设备 | 最终状态 |
|---|---|---|---|---|
| Mac mini | `spacetouch` | SPACETOUCH，CoreAudio 名称为 `USB Audio` | `Mac mini Speakers` | 插件在线，通话空闲 |
| 树莓派 `10.250.0.7` | `sakshat` | `USB PnP Audio Device` | 使用同一个 USB PnP 输出 | 插件在线，通话空闲，SDK 已完成数码管熄灭写入 |

两端均只启用对应插件。更新前后的房间密钥、对端、模式、监听地址及音频设备设置逐项比较一致，结果只保留布尔值。最终检查未发现测试进程或测试通话遗留。

树莓派保持测试前的输出静音状态。USB PnP 输出在线，输入仍报告 `device stopped delivering audio; retrying`。按用户要求停止音频优化，本轮结果不能视为完整双向语音已通过。

## 验证结果

| 检查 | 结果 | 证据 |
|---|---|---|
| 测试先行 | 旧版本不识别 `plugin`，新增实现前已保留失败结果 | `.cache/evidence/swiss-plugin/plugins-before.log` |
| 插件进程 E2E | 4 项通过，覆盖真实 CLI、API、配对、UDP 通话及 SDK 子进程；GPIO 和 USB 按键由测试构建模拟 | `.cache/evidence/plugins-process-e2e.json` |
| 插件 race 构建 E2E | 4 项通过 | `.cache/evidence/swiss-plugin/plugins-race.log` |
| Talk 提取后的 race 构建 E2E | 8 项通过 | `.cache/evidence/swiss-plugin/talk-after-extraction.log` |
| 完整检查 | `make check` 通过，退出码为 0 | `.cache/evidence/swiss-plugin/make-check-final.log` |
| 树莓派原生 SDK | 加载已安装的 `sakshat` SDK `version 0.0.2`，读取真实 GPIO 电平，4 次显示／熄灭写入获得 ACK，退出码为 0 | `.cache/evidence/swiss-plugin/sdk-native.json` |
| Mac 实体播放／暂停键接听 | 来电时按键，动作数由 1 增至 2，两端从来电／拨号转为已接通；用户确认接听 | `.cache/evidence/swiss-plugin/live-incoming.json` |
| Mac 同键挂断 | 再次按键，动作数由 2 增至 3，两端回到空闲；用户确认「已按，已经挂断」 | `.cache/evidence/swiss-plugin/live-incoming.json` |
| 通话状态驱动树莓派显示 | 拨号时交替显示／熄灭 `6702`，接通后常亮，挂断后熄灭；依据真实 SDK 写入 ACK | `.cache/evidence/swiss-plugin/live-incoming.json` |

首轮人工拨号监听超时，保留为失败记录：`.cache/evidence/swiss-plugin/live-plugins.json`。后续来电测试开始前，插件动作数已为 1；这证明额外按键动作已被接收，但该轮没有留下完整的拨号状态转换记录。拨号逻辑通过进程 E2E 验证，人工接听、挂断由后续成功记录确认。

## 尚未现场确认

树莓派 SDK 和 GPIO 已实测，但无人现场按压套件左、右按钮，也无人观察数码管外观。因此，实体按钮操作和屏幕显示效果仍待现场确认。模拟 GPIO 的 E2E 已覆盖左键拨号／接听、右键取消／挂断，以及启动按住、按住不重复、同时按键和驱动重连。

显示状态中的 `visible` 表示 SDK 完成对应写入，不能替代人工或相机观察。Mac 插件的实体接听、挂断结果不代表树莓派实体按钮已通过验收。

## 重复执行

在仓库根目录运行：

```sh
make check
```

完整检查会构建测试程序并串行运行各进程 E2E，结果写入 `.cache/evidence/`。插件测试产物位于 `.cache/e2e/plugins-process/`，包括 SDK 显示轨迹及进程日志；测试构建使用模拟硬件，正式部署构建不启用模拟回退。

已有测试程序时，可分别重跑插件与 Talk 验证：

```sh
WIRECTL_TEST_BINARY="$PWD/bin/wirectl-e2e" PYTHONDONTWRITEBYTECODE=1 python3 tests/e2e/test_plugins_api.py
WIRECTL_TEST_BINARY="$PWD/bin/wirectl-e2e" PYTHONDONTWRITEBYTECODE=1 python3 tests/e2e/test_talk_api.py
```

真实硬件测试需要独立安排观察人员。本轮原始记录、最终状态及汇总位于 `.cache/evidence/swiss-plugin/`，汇总文件为 `results.json`。部署备份含私有配置，仅保存在本地缓存，不提交到仓库。

## 2026-11-15 现场回归

用户现场报告：0.7 来电数字闪烁但不响铃，两端接通后均听不到语音，数码管闪烁过快且方向倒置。原生检查确认，0.7 输出仍为静音，输入报告停流；Mac 的非零语音电平已到达 0.7。解除输出静音后，0.7 的 USB PnP 播放电平恢复，但输入仍离线。

数码管调整为亮 2 秒、灭 1 秒，使用 SDK 公共 `ic` 接口旋转字符位置和段码，并在闪烁期间保留显示内存。新增进程 E2E 先在旧程序上确认方向错误，再验证旋转段码 `[0x5b, 0x3f, 0x38, 0x6f]`、可见时间和仅写入一次四位段码。实测可见间隔约 1.95 秒。5 项插件 E2E、8 项 Talk E2E 和完整 `make check` 通过，日志位于 `.cache/evidence/talk-field-20261115/`。

原生音频仍待验收：指定 ALSA 硬件直接采集的候选也未恢复录音，退出 Talk 后独立 `arecord` 同样失败或超时，USB 软件重置未恢复。内核反复出现 `Undervoltage detected!` 和 `usb_set_interface failed (-32)`。用户确认原电源额定为 1A，之后换成 5V/2.4A；重启后仍观察到 `throttled=0x50005`。这些结果表明需继续检查供电和 USB 状态，不能将全部音频问题归因于 ALSA 共享采集，也不能宣称双向语音已修复。

可使用下列原生检查连续采样运行中的两端会话；不录音，不注入播放声音。`--require-active` 用于已接通的现场通话。

```sh
python3 tests/e2e/test_talk_native.py --ssh-host root@HOST --identity ~/.ssh/KEY --seconds 15 --require-active --report native-talk.json
```

### USB 主机驱动对照与现场语音

换电源重启后，USB PnP 独立录音在 48kHz 和 16kHz 下恢复，但同时录放仍在两个采样率下均报 I/O 错误。指定硬件直接采集的候选未解决问题，已撤回，最终程序保留原生采集策略。

当前环境为 Raspberry Pi 3 Model B Rev 1.2、Ubuntu 22.04、内核 `5.15.0-1113-raspi`，启动配置强制启用了 `dtoverlay=dwc2`。用户明确授权后，备份 `/boot/firmware/config.txt` 为 `/boot/firmware/config.txt.wirectl-before-usb-20261115`，仅注释该行，改用内核已有的 `dwc_otg` 并重启。此变更属于这台机器的系统配置，不由硬件插件自动执行，也不适用于所有树莓派型号。

切换后，同一设备在 48kHz、16kHz 下的两秒静默双工检查分别采满 384000、128000 字节，退出码均为 0。Talk 两端连续采样 20 秒全部在线，均检测到非零麦克风电平。原始结果为 `.cache/evidence/talk-field-20261115/alsa-duplex-dwc-otg.json` 和 `.cache/evidence/native-talk-dwc-otg.json`。

用户在 0.7 现场确认：USB PnP 铃声清楚、数字方向及闪烁速度正常，实体按钮接听成功，Mac 发送的中文语音清楚。随后将 0.7 麦克风的短录音通过 Talk 收到 Mac，再通过 Talk 回放到 0.7，用户确认自己的声音清楚。证据为 `live-ring-on-pi.json`、`live-pi-answer.json`、`mic-loopback.json`，位于 `.cache/evidence/talk-field-20261115/`。

重启后远程连接曾延迟恢复。启动日志显示 `systemd-networkd-wait-online` 等待超时，之后 SSH 与 WireGuard 才启动；`systemd-analyze` 记录总启动时间约 3 分 12 秒。SSH 后续自行恢复，没有额外回滚操作。此过程未准备自动回滚，且起初未充分说明失去远程恢复能力的风险，不能作为无人值守设备的安全切换范例。网络时间线、备份位置及回滚说明保存在同一证据目录。

按用户随后指示，Wi-Fi 配置工作已停止，临时创建的 Netplan Wi-Fi 配置及本地凭据文件均已删除，继续保留有线访问。供电仍观察到欠压标志，不能因语音测试通过而宣称供电稳定性已通过。

### 最终按钮分工

用户最终选择左键拨号／接听、右键取消／拒接／挂断。按当前板卡安装方向，左键对应 SDK `TACT_RIGHT`（BCM 20），右键对应 `TACT_LEFT`（BCM 16）。同键切换的中间候选未部署；最终程序使用上述两键分工。

新增 E2E 先确认旧映射不符合预期，再覆盖左键拨号／接听、右键取消／拒接／挂断，以及左键在通话中不挂断、右键空闲时不拨号。6 项插件 E2E、8 项 Talk E2E 和最终 `make check` 全部通过，完整日志为 `.cache/evidence/talk-field-20261115/make-check-left-right.log`。

两端最终运行 `1.0.5-dev.field.20261115.4`，保留原房间、密钥、对端及音频设备设置。安装后首次现场按右键时实际拒接了来电，保留为未通过的左键接听测试；再次测试由用户明确按左键接听、右键挂断，程序同时确认两端已接通后回到空闲、数码管熄灭。成功记录为 `.cache/evidence/talk-field-20261115/physical-left-right.json`，首次右键拒接记录为 `physical-left-right-right-press.json`。
