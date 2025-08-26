import os
import time
import glob

def find_match_positions(data, pattern):
    """在数据中查找模式的所有出现位置"""
    positions = []
    pattern_bytes = bytes.fromhex(pattern)
    start = 0
    while True:
        pos = data.find(pattern_bytes, start)
        if pos == -1:
            break
        positions.append(pos)
        start = pos + 1
    return positions

def extract_hex_values(data, positions, offset):
    """从指定位置提取十六进制值"""
    values = []
    for pos in positions:
        if pos + offset + 2 <= len(data):
            value = data[pos + offset:pos + offset + 2]
            values.append(value.hex().upper())
    return values

def normalize_and_deduplicate(values_list):
    """标准化格式并去重：小数字在前，大数字在后"""
    normalized_list = []
    
    for a, b in values_list:
        # 确保小数字在前，大数字在后
        if a > b:
            a, b = b, a
        normalized_list.append((a, b))
    
    # 去重并排序
    unique_sorted_list = sorted(set(normalized_list), key=lambda x: (x[0], x[1]))
    
    return unique_sorted_list

def main():
    start_time = time.time()
    
    # 自动读取原版dat文件
    original_dat_dir = "原"
    original_dat_files = glob.glob(os.path.join(original_dat_dir, "*.dat"))
    
    if not original_dat_files:
        print("在原版dat目录下未找到.dat文件")
        return
    
    # 自动读取改版dat文件
    target_dat_dir = "改"
    target_dat_files = glob.glob(os.path.join(target_dat_dir, "*.dat"))
    
    if not target_dat_files:
        print("在改版dat目录下未找到.dat文件")
        return
    
    # 选择第一个找到的文件
    original_dat_path = original_dat_files[0]
    target_dat_path = target_dat_files[0]
    
    print(f"自动选择原版dat文件: {os.path.basename(original_dat_path)}")
    print(f"自动选择改版dat文件: {os.path.basename(target_dat_path)}")
    
    # 读取文件
    try:
        with open(original_dat_path, 'rb') as f:
            original_data = f.read()
        with open(target_dat_path, 'rb') as f:
            target_data = f.read()
    except Exception as e:
        print(f"读取文件时出错: {e}")
        return
    
    # 在原版dat中搜索0A270600的所有位置
    pattern = "0A270600"
    positions = find_match_positions(original_data, pattern)
    
    if len(positions) < 2:
        print("在原版dat文件中找不到足够的匹配位置")
        return
    
    # 自动获取匹配代码
    # 第二个匹配位置后面的2字节为第一个匹配代码
    first_match_code = extract_hex_values(original_data, [positions[1]], 4)[0]
    
    # 第一个匹配位置后面的2字节为第二个匹配代码
    second_match_code = extract_hex_values(original_data, [positions[0]], 4)[0]
    
    print(f"自动获取匹配代码:")
    print(f"第一个匹配代码: {first_match_code}")
    print(f"第二个匹配代码: {second_match_code}")
    
    # 在原版和目标dat中搜索第一个匹配代码
    original_first_positions = find_match_positions(original_data, first_match_code)
    target_first_positions = find_match_positions(target_data, first_match_code)
    
    # 确保有足够的匹配位置
    min_length = min(len(original_first_positions), len(target_first_positions))
    if min_length == 0:
        print("找不到匹配代码")
        return
    
    print(f"找到 {min_length} 个匹配位置")
    
    # 创建输出目录
    output_dir = "测试"
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, "提取结果.py")
    
    results = []
    
    # 对比数据
    for i in range(min_length):
        orig_pos = original_first_positions[i]
        target_pos = target_first_positions[i]
        
        # 检查前面4字节是否可用
        if orig_pos >= 4 and target_pos >= 4:
            orig_value = original_data[orig_pos-4:orig_pos].hex().upper()
            target_value = target_data[target_pos-4:target_pos].hex().upper()
            
            if orig_value != target_value:
                # 转换为十进制
                try:
                    orig_decimal = int.from_bytes(bytes.fromhex(orig_value), 'little')
                    target_decimal = int.from_bytes(bytes.fromhex(target_value), 'little')
                    results.append((orig_decimal, target_decimal))
                except ValueError:
                    continue
    
    print(f"找到 {len(results)} 个不同的值")
    
    # 标准化并去重
    if results:
        unique_results = normalize_and_deduplicate(results)
        print(f"去重后: {len(unique_results)} 个值")
        
        # 生成数组格式
        array_lines = []
        array_lines.append("array = [")
        
        for i, (a, b) in enumerate(unique_results):
            if i == len(unique_results) - 1:
                array_lines.append(f"[{a},{b}]")
            else:
                array_lines.append(f"[{a},{b}],")
        
        array_lines.append("]")
        
        # 写入文件
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(array_lines))
            print(f"结果已保存到: {output_file}")
        except Exception as e:
            print(f"写入文件时出错: {e}")
            return
    else:
        print("没有找到需要转换的数据")
        # 创建空数组文件
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("array = []")
            print(f"已创建空数组文件: {output_file}")
        except Exception as e:
            print(f"创建文件时出错: {e}")
    
    end_time = time.time()
    print(f"处理完成，耗时: {end_time - start_time:.2f}秒")

if __name__ == "__main__":
    main()