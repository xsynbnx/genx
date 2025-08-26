import os
import re
from pathlib import Path

# 固定路径配置
H_FILE_PATH = Path("美化代码.h")  # .h文件路径
CONFIG_DIR = Path("测试/提取结果.py")       # 配置文件目录

def load_third_element(h_file):
    """从.h文件加载代码与第三个元素（按--分割），过滤无意义内容"""
    code_map = {}
    if not h_file.exists():
        print(f"错误：.h文件不存在 - {h_file}")
        return code_map
    
    try:
        with open(h_file, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                # 按--分割行（支持前后空格）
                parts = [p.strip() for p in re.split(r'\s*--\s*', line) if p.strip()]
                if len(parts) >= 3:  # 确保至少有三个元素
                    code = parts[0]  # 第一个元素作为代码（精准匹配键）
                    third_elem = parts[2]  # 第三个元素作为目标内容
                    
                    # 清洗第三个元素：过滤短整数和0x开头的十六进制值
                    clean_elem = []
                    for part in re.split(r'[\s,，;；]', third_elem):
                        # 排除短整数（1-4位数字）
                        if re.fullmatch(r'\d{1,4}', part):
                            continue
                        # 排除0x开头的十六进制（如0x4A90）
                        if re.fullmatch(r'0x[0-9A-Fa-f]+', part):
                            continue
                        # 保留其他有效文字
                        if part.strip():
                            clean_elem.append(part.strip())
                    
                    # 拼接有效内容
                    final_elem = ' '.join(clean_elem)
                    if code and final_elem:  # 只保留有有效内容的映射
                        code_map[code] = final_elem
    except Exception as e:
        print(f"加载.h文件出错：{str(e)}")
    return code_map

def process_config_file(config_file, code_map):
    """处理配置文件：直接修改原文件，添加对应第三个元素"""
    if not config_file.exists():
        print(f"错误：配置文件不存在 - {config_file}")
        return False
    
    try:
        with open(config_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        processed_lines = []
        for line in lines:
            original_line = line.rstrip('\n')
            current_line = original_line
            
            # 提取行中所有可能的代码
            codes = re.findall(r'\b\S+?\b', current_line)
            matched_elems = []
            
            for code in codes:
                # 精准匹配代码
                if code in code_map:
                    matched_elems.append(code_map[code])
            
            # 添加匹配到的元素到行尾
            if matched_elems:
                processed_line = f"{original_line} {' '.join(matched_elems)}"
            else:
                processed_line = original_line
            
            processed_lines.append(processed_line)
        
        # 直接写入原文件
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(processed_lines))
        
        print(f"处理完成：{config_file.name}")
        return True
        
    except Exception as e:
        print(f"处理文件出错：{str(e)}")
        return False

def main():
    if not CONFIG_DIR.exists():
        print(f"配置目录不存在: {CONFIG_DIR}")
        return
    
    processed_count = 0
    for config_file in CONFIG_DIR.iterdir():
        if config_file.is_file() and not config_file.name.startswith('.'):
            if process_config_file(config_file, code_map):
                processed_count += 1
    
    print(f"\n处理完成！共处理了 {processed_count} 个文件")

if __name__ == "__main__":
    main()