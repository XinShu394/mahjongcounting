#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完善版麻将分析器
整合了标准算法、分类剪枝和高效数据结构
支持：向听数计算、听牌判断、和牌检测
"""

import re
from typing import List, Dict, Tuple, Optional, Set
from enum import Enum
from dataclasses import dataclass
from collections import Counter

class IntegrityType(Enum):
    """完整性类型"""
    TYPE_0 = 0      # 完整型 (3n)
    TYPE_1 = 1      # 半不完整型/雀面不完整型 (3n+1)  
    TYPE_2 = 2      # 雀头不完整型/面子不完整型 (3n+2)
    TYPE_EX = -1    # 雀半不完整型 (3n)

@dataclass
class Tile:
    """麻将牌 - 使用整数编码提高效率"""
    value: int
    
    @classmethod
    def from_string(cls, tile_str: str) -> 'Tile':
        """从字符串创建牌 - 编码：万=0-8, 筒=16-24, 索=32-40, 字=48-96"""
        if len(tile_str) != 2:
            raise ValueError(f"Invalid tile format: {tile_str}")
        
        num = int(tile_str[0])
        suit = tile_str[1]
        
        if suit == 'm':  # 万子
            if not (1 <= num <= 9):
                raise ValueError(f"Invalid number for 万子: {num}")
            return cls(num - 1)
        elif suit == 'p':  # 筒子
            if not (1 <= num <= 9):
                raise ValueError(f"Invalid number for 筒子: {num}")
            return cls(num - 1 + 16)
        elif suit == 's':  # 索子
            if not (1 <= num <= 9):
                raise ValueError(f"Invalid number for 索子: {num}")
            return cls(num - 1 + 32)
        elif suit == 'z':  # 字牌
            if not (1 <= num <= 7):
                raise ValueError(f"Invalid number for 字牌: {num}")
            return cls((num - 1) * 8 + 48)
        else:
            raise ValueError(f"Invalid suit: {suit}")
    
    def to_string(self) -> str:
        """转换为字符串"""
        if self.value <= 8:
            return f"{self.value + 1}m"
        elif self.value <= 24:
            return f"{self.value - 15}p"
        elif self.value <= 40:
            return f"{self.value - 31}s"
        else:
            return f"{(self.value - 48) // 8 + 1}z"
    
    def __eq__(self, other):
        return isinstance(other, Tile) and self.value == other.value
    
    def __hash__(self):
        return hash(self.value)
    
    def __lt__(self, other):
        return self.value < other.value

@dataclass
class Block:
    """牌块 - 核心数据结构"""
    loc: int        # 块内首张牌的序号
    length: int     # 块内牌数
    
    @property
    def integrity(self) -> IntegrityType:
        """完整性类型"""
        if self.length < 0:
            return IntegrityType.TYPE_EX
        return IntegrityType(self.length % 3)
    
    @property
    def last_loc(self) -> int:
        """末张牌序号"""
        return self.loc + self.length - 1

class MahjongAnalyzer:
    """完善版麻将分析器"""
    
    def __init__(self):
        # 幺九牌值（国士无双用）
        self.terminal_honors = [0, 8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88, 96]
        # 所有牌值
        self.all_tiles = self._generate_all_tiles()
    
    def _generate_all_tiles(self) -> List[int]:
        """生成所有牌的值"""
        tiles = []
        # 万筒索各9张
        for base in [0, 16, 32]:
            tiles.extend(range(base, base + 9))
        # 字牌7种
        tiles.extend(range(48, 104, 8))
        return tiles
    
    def parse_hand(self, hand_str: str) -> List[Tile]:
        """解析手牌字符串"""
        pattern = r'([0-9]+)([mpsz])'
        matches = re.findall(pattern, hand_str)
        tiles = []
        
        for nums, suit in matches:
            for num in nums:
                tiles.append(Tile.from_string(f"{num}{suit}"))
        
        # 按value排序 - 关键优化
        tiles.sort(key=lambda x: x.value)
        return tiles
    
    def get_relation(self, hands: List[Tile], idx: int) -> int:
        """获取两张相邻牌的关系 - 0=相同, 1=连续, >1=间隔"""
        if idx + 1 >= len(hands):
            return float('inf')
        return hands[idx + 1].value - hands[idx].value
    
    def get_blocks(self, hands: List[Tile]) -> Tuple[List[Block], List[Block]]:
        """获取所有块 - 核心分割算法"""
        if not hands:
            return [], []
        
        blocks = []
        err_blocks = []
        temp_loc = 0
        
        # 按相邻关系分割成块
        for i in range(len(hands) - 1):
            relation = self.get_relation(hands, i)
            if relation > 1:  # 关系不是相同(0)或连续(1)
                block = Block(temp_loc, i - temp_loc + 1)
                blocks.append(block)
                
                if block.integrity != IntegrityType.TYPE_0:
                    err_blocks.append(block)
                
                # 如果有4个不完整块，无听
                if len(err_blocks) >= 4:
                    return [], []
                
                temp_loc = i + 1
        
        # 处理最后一块
        if temp_loc < len(hands):
            block = Block(temp_loc, len(hands) - temp_loc)
            blocks.append(block)
            if block.integrity != IntegrityType.TYPE_0:
                err_blocks.append(block)
        
        # 检查"完整型"块是否真的完整
        for block in blocks:
            if block.integrity == IntegrityType.TYPE_0:
                if not self._is_block_truly_complete(hands, block):
                    err_blocks.append(block)
                    # 标记为特殊情况
                    err_blocks.extend([Block(-1, -1)] * 2)  # 添加标记
                    break
        
        return blocks, err_blocks
    
    def _is_block_truly_complete(self, hands: List[Tile], block: Block) -> bool:
        """判断3n块是否真正完整 - 实现完整性Lv.2判断"""
        if block.length == 0:
            return True
        
        # 提取块内的牌
        block_tiles = hands[block.loc:block.loc + block.length]
        
        # 使用贪心算法检查是否能组成完整的面子
        return self._can_form_complete_melds(block_tiles)
    
    def _can_form_complete_melds(self, tiles: List[Tile]) -> bool:
        """检查是否能组成完整的面子（刻子+顺子）"""
        if len(tiles) % 3 != 0:
            return False
        
        # 按花色分组
        groups = self._group_by_suit(tiles)
        
        # 检查每个花色是否能组成完整面子
        for suit_tiles in groups.values():
            if not self._can_form_suit_melds(suit_tiles):
                return False
        
        return True
    
    def _group_by_suit(self, tiles: List[Tile]) -> Dict[str, List[int]]:
        """按花色分组，返回数字列表"""
        groups = {'m': [], 'p': [], 's': [], 'z': []}
        
        for tile in tiles:
            if tile.value <= 8:
                groups['m'].append(tile.value + 1)
            elif tile.value <= 24:
                groups['p'].append(tile.value - 15)
            elif tile.value <= 40:
                groups['s'].append(tile.value - 31)
            else:
                groups['z'].append((tile.value - 48) // 8 + 1)
        
        return {k: sorted(v) for k, v in groups.items() if v}
    
    def _can_form_suit_melds(self, nums: List[int]) -> bool:
        """检查单花色是否能组成面子"""
        if not nums:
            return True
        
        counter = Counter(nums)
        
        # 贪心算法：先提取刻子，再提取顺子
        for num in sorted(counter.keys()):
            # 提取刻子
            triplets = counter[num] // 3
            counter[num] -= triplets * 3
            
            # 提取顺子（只对数牌）
            if num <= 7 and all(k in counter for k in [num, num+1, num+2]):
                sequences = min(counter[num], counter[num+1], counter[num+2])
                counter[num] -= sequences
                counter[num+1] -= sequences
                counter[num+2] -= sequences
        
        # 检查是否还有剩余
        return all(count == 0 for count in counter.values())
    
    def ready_hand_judge(self, hands: List[Tile]) -> List[Tile]:
        """听牌判断主函数 - 基于分类剪枝算法"""
        ready_tiles = []
        
        # 特殊牌型检查
        if thirteen_orphans := self._thirteen_orphans_judge(hands):
            return thirteen_orphans
        
        if seven_pairs := self._seven_pairs_judge(hands):
            ready_tiles.extend(seven_pairs)
        
        # 获取块信息
        blocks, err_blocks = self.get_blocks(hands)
        
        if not blocks:
            return ready_tiles
        
        # 根据不完整块数量分类处理
        err_count = len(err_blocks)
        
        if err_count == 1:
            # 一块不完整型 - 雀面不完整型
            ready_tiles.extend(self._handle_single_incomplete(hands, blocks, err_blocks[0]))
        elif err_count == 2:
            # 两块不完整型 - 面子不完整型+雀头不完整型
            ready_tiles.extend(self._handle_double_incomplete(hands, err_blocks))
        elif err_count == 3:
            # 三块不完整型 - 复杂情况
            ready_tiles.extend(self._handle_triple_incomplete(hands, err_blocks))
        elif err_count == 5:  # 特殊标记：雀半不完整型+半不完整型
            ready_tiles.extend(self._handle_special_incomplete(hands, err_blocks))
        
        return list(set(ready_tiles))  # 去重
    
    def _thirteen_orphans_judge(self, hands: List[Tile]) -> List[Tile]:
        """国士无双判断 - 优化版"""
        if len(hands) != 13:
            return []
        
        hand_values = [tile.value for tile in hands]
        terminal_count = {}
        
        # 统计幺九牌
        for terminal in self.terminal_honors:
            count = hand_values.count(terminal)
            if count > 0:
                terminal_count[terminal] = count
        
        # 检查是否所有牌都是幺九牌
        if sum(terminal_count.values()) != 13:
            return []
        
        # 检查是否有非幺九牌
        for value in hand_values:
            if value not in self.terminal_honors:
                return []
        
        missing_terminals = [t for t in self.terminal_honors if t not in terminal_count]
        pair_terminals = [t for t, c in terminal_count.items() if c == 2]
        
        if len(missing_terminals) == 1 and len(pair_terminals) == 0:
            # 缺一张，听这张
            return [Tile(missing_terminals[0])]
        elif len(missing_terminals) == 0 and len(pair_terminals) == 1:
            # 有一对，听13面
            return [Tile(t) for t in self.terminal_honors]
        
        return []
    
    def _seven_pairs_judge(self, hands: List[Tile]) -> List[Tile]:
        """七对子判断 - 优化版"""
        if len(hands) != 13:
            return []
        
        counter = Counter(tile.value for tile in hands)
        single_tiles = [value for value, count in counter.items() if count == 1]
        pair_tiles = [value for value, count in counter.items() if count == 2]
        
        # 七对子：6个对子+1个单张
        if len(single_tiles) == 1 and len(pair_tiles) == 6:
            # 检查是否有超过2张的牌
            if any(count > 2 for count in counter.values()):
                return []
            return [Tile(single_tiles[0])]
        
        return []
    
    def _handle_single_incomplete(self, hands: List[Tile], blocks: List[Block], err_block: Block) -> List[Tile]:
        """处理单个不完整块"""
        ready_tiles = []
        
        # 遍历可能的牌
        ready_tiles.extend(self._traversal_block(hands, err_block, True))
        
        # 检查与相邻块的连接
        block_index = next(i for i, b in enumerate(blocks) if b.loc == err_block.loc)
        
        # 与前块连接
        if block_index > 0:
            joint_tile = self._joint_blocks(hands, blocks[block_index - 1], err_block)
            if joint_tile:
                ready_tiles.append(joint_tile)
        
        # 与后块连接
        if block_index < len(blocks) - 1:
            joint_tile = self._joint_blocks(hands, err_block, blocks[block_index + 1])
            if joint_tile:
                ready_tiles.append(joint_tile)
        
        return ready_tiles
    
    def _handle_double_incomplete(self, hands: List[Tile], err_blocks: List[Block]) -> List[Tile]:
        """处理两个不完整块"""
        ready_tiles = []
        
        for i, block in enumerate(err_blocks):
            # 如果另一个块能去对完整，则这个块可以遍历
            other_block = err_blocks[1 - i]
            if self._can_ignore_eyes(hands, other_block):
                ready_tiles.extend(self._traversal_block(hands, block, False))
        
        return ready_tiles
    
    def _handle_triple_incomplete(self, hands: List[Tile], err_blocks: List[Block]) -> List[Tile]:
        """处理三个不完整块"""
        # 寻找雀头不完整型块
        eyes_blocks = [b for b in err_blocks if b.integrity == IntegrityType.TYPE_2]
        if len(eyes_blocks) != 1:
            return []
        
        eyes_block = eyes_blocks[0]
        if not self._can_ignore_eyes(hands, eyes_block):
            return []
        
        # 其他两块应该能连接
        other_blocks = [b for b in err_blocks if b != eyes_block]
        if len(other_blocks) == 2:
            joint_tile = self._joint_blocks(hands, other_blocks[0], other_blocks[1])
            if joint_tile:
                return [joint_tile]
        
        return []
    
    def _handle_special_incomplete(self, hands: List[Tile], err_blocks: List[Block]) -> List[Tile]:
        """处理特殊不完整情况"""
        # 简化处理
        return []
    
    def _traversal_block(self, hands: List[Tile], block: Block, with_eyes: bool) -> List[Tile]:
        """遍历块寻找听牌"""
        if block.length == 0:
            return []
        
        ready_tiles = []
        first_tile = hands[block.loc]
        last_tile = hands[block.last_loc]
        
        # 计算遍历范围
        first_val = max(0, first_tile.value - 1)
        last_val = min(104, last_tile.value + 1)
        
        # 边界处理：不能跨花色
        if first_tile.value % 16 == 0 or first_tile.value >= 48:
            first_val = first_tile.value
        if last_tile.value % 16 == 8 or last_tile.value >= 48:
            last_val = last_tile.value
        
        # 遍历可能的牌
        for val in range(first_val, last_val + 1):
            if self._test_tile_in_block(hands, block, val, with_eyes):
                ready_tiles.append(Tile(val))
        
        return ready_tiles
    
    def _test_tile_in_block(self, hands: List[Tile], block: Block, test_val: int, with_eyes: bool) -> bool:
        """测试在块中加入牌是否能完整"""
        # 创建测试用的牌组
        test_tiles = hands[block.loc:block.loc + block.length] + [Tile(test_val)]
        test_tiles.sort(key=lambda x: x.value)
        
        if with_eyes:
            return self._can_form_with_eyes(test_tiles)
        else:
            return self._can_form_complete_melds(test_tiles)
    
    def _can_form_with_eyes(self, tiles: List[Tile]) -> bool:
        """检查是否能组成带雀头的完整型"""
        if len(tiles) % 3 != 2:
            return False
        
        # 尝试每个可能的雀头
        counter = Counter(tile.value for tile in tiles)
        
        for tile_val, count in counter.items():
            if count >= 2:
                # 尝试用这个做雀头
                test_tiles = [t for t in tiles if t.value != tile_val]
                test_tiles.extend([Tile(tile_val)] * (count - 2))
                
                if self._can_form_complete_melds(test_tiles):
                    return True
        
        return False
    
    def _can_ignore_eyes(self, hands: List[Tile], block: Block) -> bool:
        """检查块是否能去对完整"""
        block_tiles = hands[block.loc:block.loc + block.length]
        counter = Counter(tile.value for tile in block_tiles)
        
        # 尝试去掉每个对子
        for tile_val, count in counter.items():
            if count >= 2:
                test_tiles = [t for t in block_tiles if t.value != tile_val]
                test_tiles.extend([Tile(tile_val)] * (count - 2))
                
                if self._can_form_complete_melds(test_tiles):
                    return True
        
        return False
    
    def _joint_blocks(self, hands: List[Tile], front_block: Block, follow_block: Block) -> Optional[Tile]:
        """连接两个相邻块"""
        # 检查块是否相邻
        if follow_block.loc - front_block.last_loc != 1:
            return None
        
        # 检查中间的关系
        relation = self.get_relation(hands, front_block.last_loc)
        if relation != 2:  # 不是隔一张
            return None
        
        # 计算中间的牌
        middle_val = hands[front_block.last_loc].value + 1
        
        # 检查连接后是否完整
        joint_tiles = hands[front_block.loc:follow_block.loc + follow_block.length] + [Tile(middle_val)]
        joint_tiles.sort(key=lambda x: x.value)
        
        if self._can_form_with_eyes(joint_tiles):
            return Tile(middle_val)
        
        return None
    
    def calculate_shanten(self, hand_str: str) -> Dict:
        """计算向听数 - 主函数"""
        try:
            hands = self.parse_hand(hand_str)
        except Exception as e:
            return {
                'error': f"解析错误: {e}",
                'hand': hand_str,
                'shanten': -2
            }
        
        tile_count = len(hands)
        
        result = {
            'hand': hand_str,
            'tiles': [tile.to_string() for tile in hands],
            'tile_count': tile_count,
            'shanten': -2,
            'ready_tiles': [],
            'ready_count': 0,
            'status': '未知',
            'analysis': {}
        }
        
        # 检查牌数是否合理
        if tile_count == 14:
            # 和牌检查
            if self._is_winning_hand(hands):
                result.update({
                    'shanten': -1,
                    'status': '和牌',
                    'analysis': {'type': '已和牌'}
                })
            else:
                result.update({
                    'shanten': 1,
                    'status': '1向听'
                })
        elif tile_count == 13:
            # 听牌检查
            ready_tiles = self.ready_hand_judge(hands)
            if ready_tiles:
                # 计算剩余张数
                ready_with_count = []
                total_ready = 0
                
                for tile in ready_tiles:
                    remaining = 4 - sum(1 for h in hands if h.value == tile.value)
                    if remaining > 0:
                        ready_with_count.append((tile.to_string(), remaining))
                        total_ready += remaining
                
                result.update({
                    'shanten': 0,
                    'status': '听牌',
                    'ready_tiles': [t[0] for t in ready_with_count],
                    'ready_count': total_ready,
                    'analysis': {
                        'type': '听牌',
                        'ready_detail': ready_with_count
                    }
                })
            else:
                result.update({
                    'shanten': 1,
                    'status': '1向听'
                })
        else:
            # 简化的多向听计算
            if tile_count < 13:
                estimated_shanten = (13 - tile_count + 2) // 3
            else:
                estimated_shanten = 2
            
            result.update({
                'shanten': estimated_shanten,
                'status': f'{estimated_shanten}向听'
            })
        
        return result
    
    def _is_winning_hand(self, hands: List[Tile]) -> bool:
        """检查是否为和牌"""
        if len(hands) != 14:
            return False
        
        # 检查特殊牌型
        if self._is_thirteen_orphans_winning(hands):
            return True
        
        if self._is_seven_pairs_winning(hands):
            return True
        
        # 检查一般形
        return self._is_normal_winning(hands)
    
    def _is_thirteen_orphans_winning(self, hands: List[Tile]) -> bool:
        """检查国士无双和牌"""
        hand_values = [tile.value for tile in hands]
        counter = Counter(hand_values)
        
        # 必须有一个对子，其余各一张
        pair_count = sum(1 for count in counter.values() if count == 2)
        single_count = sum(1 for count in counter.values() if count == 1)
        
        if pair_count != 1 or single_count != 12:
            return False
        
        # 所有牌必须是幺九牌
        return all(value in self.terminal_honors for value in hand_values)
    
    def _is_seven_pairs_winning(self, hands: List[Tile]) -> bool:
        """检查七对子和牌"""
        counter = Counter(tile.value for tile in hands)
        
        # 必须是7个对子
        return len(counter) == 7 and all(count == 2 for count in counter.values())
    
    def _is_normal_winning(self, hands: List[Tile]) -> bool:
        """检查一般形和牌"""
        # 尝试每个可能的雀头
        counter = Counter(tile.value for tile in hands)
        
        for tile_val, count in counter.items():
            if count >= 2:
                # 用这个做雀头
                remaining_tiles = [t for t in hands if t.value != tile_val]
                remaining_tiles.extend([Tile(tile_val)] * (count - 2))
                
                if self._can_form_complete_melds(remaining_tiles):
                    return True
        
        return False

def main():
    """主程序 - 完整的交互界面"""
    analyzer = MahjongAnalyzer()
    
    print("🀄 完善版麻将分析器")
    print("=" * 50)
    print("功能：向听数计算、听牌判断、和牌检测")
    print("算法：标准减算法 + 分类剪枝优化")
    print("输入格式：123m456s789p1z")
    print("输入 'quit' 退出，'test' 运行测试")
    print()
    
    def run_tests():
        """运行测试用例"""
        test_cases = [
            ("19m19s19p1234567z", "国士无双听牌"),
            ("1122334455667m", "七对子听牌"),
            ("123m456s789p11z", "一般形听牌"),
            ("111222333444m11z", "一般形和牌"),
            ("19m19s19p12345677z", "国士无双和牌"),
            ("1122334455667788m", "七对子和牌"),
            ("123m456s789p123z", "1向听"),
            ("147m258s369p1234z", "多向听"),
        ]
        
        print("=== 测试用例 ===")
        for hand_str, desc in test_cases:
            result = analyzer.calculate_shanten(hand_str)
            print(f"\n{desc}：{hand_str}")
            if 'error' in result:
                print(f"❌ {result['error']}")
                continue
            
            print(f"解析：{result['tiles']} ({result['tile_count']}张)")
            print(f"状态：{result['status']}")
            
            if result['ready_tiles']:
                ready_str = ' '.join([f"{tile}({count}枚)" 
                                    for tile, count in result['analysis']['ready_detail']])
                print(f"🎯 听牌：{ready_str} (共{result['ready_count']}枚)")
            
            print("-" * 40)
    
    # 交互模式
    while True:
        try:
            user_input = input("\n请输入手牌: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("再见！")
                break
            
            if user_input.lower() == 'test':
                run_tests()
                continue
            
            if user_input.lower() == 'help':
                print("\n帮助信息：")
                print("• 万子：1-9m (例：123m)")
                print("• 筒子：1-9p (例：456p)")
                print("• 索子：1-9s (例：789s)")
                print("• 字牌：1-7z (例：11z)")
                print("• 示例：123m456s789p11z (13张)")
                continue
            
            if not user_input:
                continue
            
            # 分析手牌
            result = analyzer.calculate_shanten(user_input)
            
            if 'error' in result:
                print(f"❌ {result['error']}")
                continue
            
            print(f"\n📋 分析结果：")
            print(f"手牌：{result['hand']}")
            print(f"解析：{result['tiles']} ({result['tile_count']}张)")
            print(f"向听数：{result['shanten']}")
            print(f"状态：{result['status']}")
            
            if result['ready_tiles']:
                if result['analysis'].get('ready_detail'):
                    ready_str = ' '.join([f"{tile}({count}枚)" 
                                        for tile, count in result['analysis']['ready_detail']])
                    print(f"🎯 听牌：{ready_str}")
                    print(f"📊 总计：{result['ready_count']}枚")
                else:
                    print(f"🎯 听牌：{' '.join(result['ready_tiles'])}")
            
        except KeyboardInterrupt:
            print("\n\n再见！")
            break
        except Exception as e:
            print(f"错误：{e}")

if __name__ == "__main__":
    main()
