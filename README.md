# Texas Poke

Texas Poke 是一个德州扑克训练、授权牌桌测试和离线截图复盘工具。它可以读取结构化牌局状态，计算胜率、平局率、底池赔率和跟注 EV（Expected Value，期望收益），并给出弃牌、过牌、跟注、下注或加注建议。

本项目不面向第三方线上牌局实时作弊场景。自动截图和后续 OCR（Optical Character Recognition，光学字符识别）只能用于自研牌桌、获得授权的测试环境、训练器或一手牌结束后的离线复盘。

## 项目用途

- 训练德州扑克概率和底池赔率判断。
- 分析离线手牌截图对应的牌局状态。
- 为自研或授权牌桌提供可插拔的概率计算和决策建议模块。
- 后续接入 OCR、牌桌 API 或前端界面时复用同一套 `GameState` 数据模型。

## 运行环境

- Windows
- Python 3.10 或更高版本，当前开发环境使用 Python 3.12
- PowerShell 终端

基础概率分析不需要第三方依赖。自动截图需要安装可选依赖。

## 安装依赖

在项目根目录执行：

```powershell
python -m pip install -e .
```

如果需要自动截图：

```powershell
python -m pip install -e ".[screenshot]"
```

如果后续接入 OCR：

```powershell
python -m pip install -e ".[ocr]"
```

## 启动命令

分析示例牌局：

```powershell
python -m texas_poke.cli analyze --state examples\sample_hand.json --iterations 20000 --seed 7
```

输出 JSON 报告：

```powershell
python -m texas_poke.cli analyze --state examples\sample_hand.json --json
```

在授权场景截图：

```powershell
python -m texas_poke.cli capture --output screenshots\hand_001.png
```

只截取指定区域，格式为 `x,y,w,h`：

```powershell
python -m texas_poke.cli capture --output screenshots\hand_001.png --region 100,100,900,700
```

分析截图及其同名 JSON 标注文件：

```powershell
python -m texas_poke.cli analyze-screenshot --image screenshots\hand_001.png --iterations 20000
```

`analyze-screenshot` 当前会读取 `screenshots\hand_001.json`。这样做是为了先验证牌局分析链路，再逐步替换为真实 OCR 适配器。

## 牌局 JSON 格式

```json
{
  "hero_cards": ["Ah", "Kh"],
  "board_cards": ["Qh", "Jh", "2c"],
  "pot": 100,
  "to_call": 25,
  "opponents": 1,
  "street": "flop",
  "position": "button",
  "effective_stack": 500,
  "min_raise": 75,
  "notes": ["示例：翻牌圈有坚果同花听牌和顺子听牌。"]
}
```

牌面写法：

- 点数：`2` 到 `9`、`T`、`J`、`Q`、`K`、`A`
- 花色：`c` 梅花、`d` 方块、`h` 红桃、`s` 黑桃
- 示例：`As` 表示黑桃 A，`Th` 表示红桃 10

## 项目结构

```text
.
├── examples
│   └── sample_hand.json
├── src
│   └── texas_poke
│       ├── cards.py        # 牌面解析和牌库生成
│       ├── cli.py          # 命令行入口
│       ├── decision.py     # 底池赔率、EV 和行动建议
│       ├── equity.py       # 精确枚举和 Monte Carlo 胜率模拟
│       ├── evaluator.py    # 5-7 张牌牌力评估
│       ├── models.py       # 牌局状态数据模型
│       ├── ocr.py          # 截图到牌局状态的适配层
│       └── screenshot.py   # 授权场景截图模块
├── tests
│   └── test_core.py
├── pyproject.toml
└── README.md
```

## 核心功能

- 解析手牌和公共牌，并拒绝重复牌。
- 评估德州扑克 5-7 张牌的最佳牌型。
- 单挑场景在组合量可控时使用精确枚举。
- 多人或复杂场景使用 Monte Carlo 随机模拟。
- 计算：
  - 权益 equity
  - 胜率
  - 平局率
  - 失败率
  - 底池赔率
  - 跟注 EV
- 输出行动建议：
  - 弃牌
  - 过牌
  - 跟注
  - 下注
  - 加注
- 支持截图保存和截图同名 JSON 复盘流程。

## 实现方案说明

当前版本把 OCR 识别和决策引擎解耦：

1. `screenshot.py` 只负责在授权场景保存截图。
2. `ocr.py` 当前读取截图同名 JSON，模拟 OCR 的结构化输出。
3. `models.py` 把所有来源统一成 `GameState`。
4. `equity.py` 计算胜率和权益。
5. `decision.py` 根据权益、底池赔率和 EV 给出建议。

后续接 OCR 时，不需要改概率和决策模块，只需要让 OCR 适配器输出同样格式的 JSON 或直接返回 `GameState`。

## 注意事项

- 本工具不是 GTO（Game Theory Optimal，博弈论最优）求解器，当前建议属于可解释启发式策略。
- 没有对手范围建模时，胜率默认把对手当作随机手牌，真实牌局中会有偏差。
- 多人底池下权益实现率通常下降，边缘跟注需要更谨慎。
- OCR 容易受字体、牌桌皮肤、分辨率、遮挡和语言影响，必须先做人工校验。
- 自动截图只能用于自研牌桌、授权测试环境或离线复盘，不能用于第三方线上实时辅助。

## 常见问题

### 为什么截图分析还需要同名 JSON？

这是为了先保证概率计算和决策建议正确。真实 OCR 的误识别风险很高，如果直接把不稳定识别结果喂给决策引擎，用户很难判断是识别错了还是策略错了。

### 为什么有时不是精确计算？

翻前或多人底池组合量很大，精确枚举会明显变慢。当前策略是在单挑且组合量可控时精确枚举，否则使用 Monte Carlo 模拟。

### 如何提高胜率估算稳定性？

提高 `--iterations`，例如：

```powershell
python -m texas_poke.cli analyze --state examples\sample_hand.json --iterations 100000
```

代价是计算时间更长。

### 后续怎么接真实 OCR？

在 `src\texas_poke\ocr.py` 中新增适配器，把识别出的手牌、公共牌、底池、需跟注金额、对手数和街道转换成 `GameState`。建议先保存 OCR 原始结果，方便排查误识别。

### 后续怎么做前端？

可以用本项目作为后端核心，增加一个 Web 或桌面界面：

- 左侧输入牌局状态或导入截图。
- 中间显示胜率、底池赔率和 EV。
- 右侧显示行动建议、下注尺度和风险提示。
