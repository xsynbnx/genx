名称:__PYVENV_LAUNCHER__
import os
import re
import binascii
import glob
import shutil
from typing import List, Dict


# ====================== 终端颜色 ======================
RED = '\033[91m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
NC = '\033[0m'  # 清除颜色


# ====================== 固定路径 ======================
CONFIG_DIR = "/storage/emulated/0/TA美化制作专区/配置/"
DATA_DIR = "/storage/emulated/0/TA美化制作专区/存放值/"       # 修改后文件存放路径
UEXP_PACK_DIR = "/storage/emulated/0/TA美化制作专区/uexp打包/"  # 分类目标路径
PAK_DIR = "/storage/emulated/0/TA美化制作专区/pak/"             # PAK文件目录


# ====================== 核心函数 ======================
def read_numbers(config_path: str) -> List[int]:
    """读取配置文件中的所有数字（每行提取所有数字，忽略注释）"""
    numbers = []
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):  # 跳过空行/纯注释行
                    continue
                # 提取所有数字（支持多行多数字，兼容空格分隔格式）
                nums = re.findall(r'\d+', line)
                for num_str in nums:
                    try:
                        num = int(num_str)
                        numbers.append(num)
                    except ValueError:
                        print(f"{YELLOW}[提示]{NC} 忽略无效数字：{num_str}")
        if not numbers:
            print(f"{RED}[错误]{NC} 配置文件中未找到有效数字！")
            return []
        return numbers
    except Exception as e:
        print(f"{RED}[错误]{NC} 读取配置文件失败: {e}")
        return []


def DEC_to_HEX(decimal_number: int) -> str:
    """十进制转4字节小端序十六进制（8位字符串）"""
    hex_8bit = format(decimal_number, '08X')  
    hex_parts = [hex_8bit[i:i+2] for i in range(0, 8, 2)]
    reversed_hex = ''.join(hex_parts[::-1])
    return reversed_hex


def has_any_target(content: bytes, numbers: List[int]) -> bool:
    """检查内容中是否存在任何目标十六进制序列"""
    for num in numbers:
        target_hex = DEC_to_HEX(num)
        target_bytes = binascii.unhexlify(target_hex)
        if content.find(target_bytes) != -1:
            return True  # 找到至少一个目标序列
    return False  # 无任何目标序列


def merge_files(source_dir: str) -> tuple[str, List[Dict]]:
    """合并目录中的所有文件到临时文件，返回临时文件路径和文件信息列表"""
    temp_path = os.path.join(source_dir, "temp_merged.bin")
    file_info = []  # 存储每个文件的信息: filename, offset(偏移量), size(大小)
    current_offset = 0

    with open(temp_path, 'wb') as merged_file:
        for filename in os.listdir(source_dir):
            file_path = os.path.join(source_dir, filename)
            if os.path.isfile(file_path) and filename != "temp_merged.bin":  # 排除临时文件本身
                with open(file_path, 'rb') as f:
                    content = f.read()
                    file_size = len(content)
                    merged_file.write(content)
                    # 记录文件信息
                    file_info.append({
                        "filename": filename,
                        "offset": current_offset,
                        "size": file_size
                    })
                    current_offset += file_size

    return temp_path, file_info


def split_files(temp_path: str, file_info: List[Dict], target_dir: str):
    """从临时合并文件拆分出原始文件"""
    with open(temp_path, 'rb') as merged_file:
        for info in file_info:
            filename = info["filename"]
            offset = info["offset"]
            size = info["size"]
            # 定位到文件在合并文件中的位置并读取
            merged_file.seek(offset)
            content = merged_file.read(size)
            # 写回原文件
            target_path = os.path.join(target_dir, filename)
            with open(target_path, 'wb') as f:
                f.write(content)


def process_merged_file(
    temp_path: str,
    numbers: List[int],
    quality_code: str,
    color_choice: int
) -> bool:
    """批量处理临时合并文件，返回是否有修改"""
    # 7字节颜色前缀（14位十六进制）
    COLOR_PREFIX = {
        1: '00000005000000',  # 紫色
        2: '00000006000000',  # 粉色
        3: '00000007000000',  # 红色
        4: '00000008000000',  # 橙色
        5: '00000009000000',  # 金色
        6: '0000006C000000'   # 地铁金色
    }
    replace_prefix = COLOR_PREFIX[color_choice]
    replace_bytes = binascii.unhexlify(replace_prefix + quality_code)
    marker_bytes = binascii.unhexlify(quality_code)  # 特征码字节

    try:
        # 读取临时合并文件内容
        with open(temp_path, 'rb') as f:
            content = f.read()

        # 检查是否有目标序列
        if not has_any_target(content, numbers):
            print(f"  {YELLOW}×{NC} 临时文件中未找到任何目标十六进制序列，无需修改")
            return False

        # 转为可变字节数组准备修改
        content = bytearray(content)
        modified = False

        # 遍历所有数字对应的目标序列
        for num in numbers:
            target_hex = DEC_to_HEX(num)
            target_bytes = binascii.unhexlify(target_hex)

            pos = 0
            while True:
                # 查找当前目标序列
                pos = content.find(target_bytes, pos)
                if pos == -1:
                    break  # 该目标序列无更多匹配

                # 在目标序列后方查找特征码
                marker_pos = content.find(marker_bytes, pos + len(target_bytes))
                if marker_pos == -1:
                    pos += len(target_bytes)  # 跳过当前目标继续查找
                    continue

                # 校验修改范围并执行修改
                if marker_pos >= 7 and (marker_pos + len(marker_bytes)) <= len(content):
                    start = marker_pos - 7
                    end = marker_pos + len(marker_bytes)
                    content[start:end] = replace_bytes
                    modified = True
                    print(f"  - 匹配修改：\n    数字: {num}\n    目标序列: {target_hex}\n    目标位置: 0x{pos:X}\n    特征码位置: 0x{marker_pos:X}")

                # 跳过当前特征码，避免重复修改
                pos = marker_pos + len(marker_bytes)

        # 写回修改后的内容
        if modified:
            with open(temp_path, 'wb') as f:
                f.write(content)
            return True
        else:
            print(f"  {YELLOW}×{NC} 找到目标序列，但未匹配到特征码，未修改")
            return False

    except Exception as e:
        print(f"{RED}[错误]{NC} 处理临时文件失败: {e}")
        return False


# ====================== 分类+打包功能 ======================
def classify_modified_files(source_dir: str, target_dir: str) -> int:
    """将source_dir中的文件按编号分类到target_dir的子文件夹"""
    categories = [
        (0, 999, "file_0"),
        (1000, 1999, "file_1000"),
        (2000, 2999, "file_2000"),
        (3000, 3999, "file_3000"),
        (4000, 4999, "file_4000"),
        (5000, 5999, "file_5000"),
        (6000, 6999, "file_6000"),
        (7000, 7999, "file_7000"),
        (8000, 8999, "file_8000")
    ]
    os.makedirs(target_dir, exist_ok=True)
    for _, _, folder_name in categories:
        os.makedirs(os.path.join(target_dir, folder_name), exist_ok=True)

    classified_count = 0
    unclassified_files = []

    for filename in os.listdir(source_dir):
        file_path = os.path.join(source_dir, filename)
        if not os.path.isfile(file_path) or filename == "temp_merged.bin":  # 排除临时文件
            continue

        base_name = os.path.splitext(filename)[0]
        try:
            file_number = int(base_name)
            target_folder = None
            for min_num, max_num, folder_name in categories:
                if min_num <= file_number <= max_num:
                    target_folder = folder_name
                    break
            if target_folder:
                target_path = os.path.join(target_dir, target_folder, filename)
                shutil.copy2(file_path, target_path)
                classified_count += 1
                print(f"  ✔️ 分类成功：{filename} → {target_folder}")
            else:
                unclassified_files.append(filename)
        except ValueError:
            unclassified_files.append(filename)

    if unclassified_files:
        print(f"{YELLOW}[提示]{NC} 未分类文件（共 {len(unclassified_files)} 个）：")
        for filename in unclassified_files:
            print(f"    - {filename}")

    print(f"{GREEN}[完成]{NC} 共分类 {classified_count} 个文件")
    return classified_count


def pack_files(pak_dir: str, uexp_pack_dir: str) -> bool:
    """选择PAK文件并执行打包"""
    pak_files = glob.glob(os.path.join(pak_dir, "*.pak"))
    if not pak_files:
        print(f"{RED}[错误]{NC} {pak_dir} 中未找到任何.pak文件！")
        return False

    if len(pak_files) == 1:
        selected_pak = pak_files[0]
    else:
        print(f"\n{BLUE}[选择]{NC} 检测到 {len(pak_files)} 个PAK文件：")
        for idx, pak_path in enumerate(pak_files, 1):
            print(f"  [{idx}] {os.path.basename(pak_path)}")
        while True:
            try:
                choice = int(input(f"请输入序号（1~{len(pak_files)}）："))
                if 1 <= choice <= len(pak_files):
                    selected_pak = pak_files[choice - 1]
                    break
                print(f"{RED}[错误]{NC} 无效选择，请输入1~{len(pak_files)}之间的数字")
            except ValueError:
                print(f"{RED}[错误]{NC} 请输入有效数字")

    cmd = f'./paks -a -r "{selected_pak}" "{uexp_pack_dir}"'
    print(f"\n{BLUE}[执行]{NC} 打包命令：{cmd}")

    try:
        exit_code = os.system(cmd)
        if exit_code == 0:
            print(f"{GREEN}[成功]{NC} 打包完成！")
            return True
        else:
            print(f"{RED}[错误]{NC} 打包失败，返回码：{exit_code}")
            return False
    except Exception as e:
        print(f"{RED}[错误]{NC} 执行打包时发生异常：{e}")
        return False


# ====================== 主流程 ======================
def main():
    # 1. 检查并创建固定目录
    os.makedirs(CONFIG_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    # 2. 选择配置文件格式
    print(f"{BLUE}[选择配置格式]{NC}")
    print("1. .py格式配置文件")
    print("2. .txt格式配置文件（数字以空格分隔）")
    try:
        format_choice = int(input("请输入选择（1或2）："))
        if format_choice not in [1, 2]:
            raise ValueError
    except ValueError:
        print(f"{RED}[错误]{NC} 无效选择，必须输入1或2")
        return

    # 3. 根据选择筛选对应格式的配置文件
    if format_choice == 1:
        config_files = [f for f in os.listdir(CONFIG_DIR) 
                      if os.path.isfile(os.path.join(CONFIG_DIR, f)) 
                      and f.lower().endswith('.py')]
        format_name = ".py格式"
    else:
        config_files = [f for f in os.listdir(CONFIG_DIR) 
                      if os.path.isfile(os.path.join(CONFIG_DIR, f)) 
                      and f.lower().endswith('.txt')]
        format_name = ".txt格式"

    # 检查是否有对应格式的文件
    if not config_files:
        print(f"{RED}[错误]{NC} 配置目录中未找到{format_name}文件：{CONFIG_DIR}")
        return

    # 4. 选择具体的配置文件
    print(f"\n{BLUE}[选择{format_name}配置文件]{NC}")
    for i, file in enumerate(config_files, 1):
        print(f"  [{i}] {file}")
    
    try:
        choice = int(input(f"请选择配置文件序号 (1-{len(config_files)}): "))
        if choice < 1 or choice > len(config_files):
            raise ValueError
    except ValueError:
        print(f"{RED}[错误]{NC} 无效的选择")
        return
    
    config_path = os.path.join(CONFIG_DIR, config_files[choice-1])
    print(f"已选择配置文件: {GREEN}{config_path}{NC}")
    
    # 读取配置文件中的数字
    numbers = read_numbers(config_path)
    if not numbers:
        return

    # 5. 输入品质特征码
    quality_code = input("请输入品质特征码（4位十六进制，如 FD98）：").strip().upper()
    while len(quality_code) != 4 or not all(c in '0123456789ABCDEF' for c in quality_code):
        print(f"{RED}[错误]{NC} 特征码必须是4位十六进制（如 FD98）")
        quality_code = input("重新输入：").strip().upper()

    # 6. 选择颜色
    color_choice = int(input("""请选择颜色：
1. 紫色（00000005000000）
2. 粉色（00000006000000）
3. 红色（00000007000000）
4. 橙色（00000008000000）
5. 金色（00000009000000）
6. 地铁金色（0000006C000000）
输入1-6："""))
    while color_choice not in range(1, 7):
        print(f"{RED}[错误]{NC} 输入错误，请重新选择（1-6）")
        color_choice = int(input())

    # 7. 处理文件（合并→批量修改→拆分）
    if not os.path.exists(DATA_DIR):
        print(f"{RED}[错误]{NC} 数据目录不存在: {DATA_DIR}")
        return

    # 7.1 合并文件到临时文件
    print(f"\n{GREEN}[开始]{NC} 合并 {DATA_DIR} 中的文件到临时文件...")
    temp_merged_path, file_info = merge_files(DATA_DIR)
    total_files = len(file_info)
    if total_files == 0:
        print(f"{YELLOW}[提示]{NC} 数据目录中没有可处理的文件")
        return
    print(f"  成功合并 {total_files} 个文件到临时文件：{temp_merged_path}")

    # 7.2 批量处理临时合并文件
    print(f"\n{GREEN}[开始]{NC} 批量处理临时合并文件...")
    modified = process_merged_file(temp_merged_path, numbers, quality_code, color_choice)

    # 7.3 拆分回原文件并清理临时文件
    modified_files = []
    if modified:
        print(f"\n{GREEN}[开始]{NC} 从临时文件拆分回原文件...")
        split_files(temp_merged_path, file_info, DATA_DIR)
        modified_files = [info["filename"] for info in file_info]  # 记录所有可能被修改的文件
    else:
        print(f"\n{YELLOW}[提示]{NC} 未修改任何内容，无需拆分")

    # 删除临时文件
    if os.path.exists(temp_merged_path):
        os.remove(temp_merged_path)
        print(f"  已删除临时文件：{temp_merged_path}")

    # 8. 分类+打包询问
    print(f"\n{BLUE}[提示]{NC} 处理后的文件已保存到 {DATA_DIR}")
    pack_choice = input("是否需要将文件分类并打包？(y/n) ").strip().lower()
    
    if pack_choice == 'y':
        print(f"\n{GREEN}[开始]{NC} 分类文件到 {UEXP_PACK_DIR}...")
        classified_count = classify_modified_files(DATA_DIR, UEXP_PACK_DIR)
        
        if classified_count > 0:
            print(f"\n{GREEN}[开始]{NC} 执行打包...")
            pack_files(PAK_DIR, UEXP_PACK_DIR)
        else:
            print(f"{YELLOW}[提示]{NC} 没有可分类的文件，跳过打包")
    else:
        print(f"{YELLOW}[提示]{NC} 已跳过分类和打包")

    # 9. 结果统计
    print(f"\n{GREEN}[完成]{NC} 共处理 {total_files} 个文件，{len(modified_files)} 个文件被修改")
    if modified_files:
        print(f"  修改的文件：{', '.join(modified_files[:5])}{'...' if len(modified_files) > 5 else ''}")  # 只显示前5个
    else:
        print(f"  {YELLOW}[提示]{NC} 未修改任何文件")


if __name__ == "__main__":
    main()