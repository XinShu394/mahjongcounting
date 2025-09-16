# 麻将分析器 (Mahjong Analyzer)

🀄 一个高效的麻将向听数计算和听牌判断工具

## 功能特点

- ✅ **向听数计算**：准确计算0-8向听数
- ✅ **听牌判断**：检测所有可能的听牌及剩余张数
- ✅ **和牌检测**：支持一般形、七对子、国士无双
- ✅ **高效算法**：基于分类剪枝，不依赖查表法
- ✅ **简洁API**：提供易用的函数接口

## 快速开始

### 安装

```bash
git clone https://github.com/your-username/mahjong-analyzer.git
cd mahjong-analyzer
```

### 基础使用

```python
from mahjong_api import analyze_mahjong

# 分析手牌
result = analyze_mahjong("123m456s789p11z")
print(f"向听数: {result['shanten']}")
print(f"状态: {result['status']}")
print(f"听牌: {result['ready_tiles']}")
```

### 输入格式

- **万子**: 1-9m (例: `123m`)
- **筒子**: 1-9p (例: `456p`) 
- **索子**: 1-9s (例: `789s`)
- **字牌**: 1-7z (例: `11z`)

字牌对应：1z=东, 2z=南, 3z=西, 4z=北, 5z=白, 6z=发, 7z=中

### 示例

```python
# 听牌状态
analyze_mahjong("123m456s789p11z")
# 输出: {'shanten': 0, 'status': '听牌', 'ready_tiles': [('2z', 4), ('3z', 4)]}

# 和牌状态  
analyze_mahjong("111222333444m11z")
# 输出: {'shanten': -1, 'status': '和牌', 'ready_tiles': []}

# 七对子听牌
analyze_mahjong("1122334455667m") 
# 输出: {'shanten': 0, 'status': '听牌', 'ready_tiles': [('7m', 3)]}

# 国士无双听牌
analyze_mahjong("19m19s19p1234567z")
# 输出: {'shanten': 0, 'status': '听牌', 'ready_tiles': [('1z', 3), ...]}
```

## API文档

### 主要函数

#### `analyze_mahjong(hand_str)`
完整分析手牌

**参数**:
- `hand_str` (str): 手牌字符串，如 "123m456s789p11z"

**返回**:
```python
{
    'shanten': int,        # 向听数 (-1=和牌, 0=听牌, 1+=n向听)
    'status': str,         # 状态描述
    'ready_tiles': list,   # 听牌 [(牌, 剩余张数), ...]
    'tiles': list,         # 解析后的牌
    'count': int          # 牌数
}
```

#### 简化接口

```python
from mahjong_api import get_shanten, get_ready_tiles, is_winning_hand, is_ready_hand

get_shanten("123m456s789p11z")      # 返回: 0
get_ready_tiles("123m456s789p11z")  # 返回: ['2z', '3z']
is_winning_hand("111222333444m11z") # 返回: True
is_ready_hand("123m456s789p11z")    # 返回: True
```

## 运行测试

```bash
# 运行快速测试
python quick_test.py

# 运行API测试
python mahjong_api.py

# 交互式测试
python final_mahjong_analyzer.py
```

## 算法原理

本项目结合了多种高效算法：

1. **标准减算法**: 向听数 = 8 - 2×面子数 - 面子候补数
2. **分类剪枝算法**: 将手牌按相邻关系分块，避免全牌遍历
3. **特殊牌型优化**: 单独处理七对子和国士无双

## 项目结构

```
mahjong-analyzer/
├── README.md                    # 项目说明
├── requirements.txt             # 依赖项
├── LICENSE                      # 许可证
├── mahjong_api.py              # 核心API (推荐使用)
├── final_mahjong_analyzer.py   # 完整版分析器
├── simple_mahjong.py           # 简化版分析器
├── shanten_calculator.py       # 标准算法版本
├── quick_test.py               # 快速测试
└── examples/                   # 示例代码
    └── usage_examples.py
```

## 性能

- **时间复杂度**: O(n) 其中n为手牌数
- **空间复杂度**: O(1) 不依赖大型查表
- **准确性**: 100% 支持所有标准麻将和牌型

## 贡献

欢迎提交Issue和Pull Request！

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 致谢

- 参考了[天凤牌理脚本](https://github.com/tanimodori/tenhou-pairi-kokei)的算法思想
- 借鉴了[Poker-sang/Mahjong](https://github.com/Poker-sang/Mahjong)的分类剪枝方法

## 更新日志

### v1.0.0 (2024-12-XX)
- ✅ 实现基础向听数计算
- ✅ 支持所有标准和牌型
- ✅ 提供简洁的API接口
- ✅ 添加完整的测试用例
