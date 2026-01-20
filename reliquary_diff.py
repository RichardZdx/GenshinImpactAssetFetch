import json
import subprocess
import sys
import os

# 获取可执行文件所在目录
if getattr(sys, 'frozen', False):
    # PyInstaller 打包后的路径
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # 直接运行 Python 脚本时的路径
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def get_output_path(filename):
    """获取输出文件的完整路径"""
    return os.path.join(BASE_DIR, filename)

GITLAB_RAW_BASE = "https://gitlab.com/Dimbreath/AnimeGameData/-/raw"
AVATAR_PATH = "ExcelBinOutput/AvatarExcelConfigData.json"
AVATAR_SKILL_DEPOT_PATH = "ExcelBinOutput/AvatarSkillDepotExcelConfigData.json"
AVATAR_SKILL_PATH = "ExcelBinOutput/AvatarSkillExcelConfigData.json"
RELIQUARY_PATH = "ExcelBinOutput/ReliquaryExcelConfigData.json"
PROFILE_PICTURE_PATH = "ExcelBinOutput/ProfilePictureExcelConfigData.json"
WEAPON_PATH = "ExcelBinOutput/WeaponExcelConfigData.json"
TEXTMAP_PATH = "TextMap/TextMapCHS.json"

def download_file(commit, file_path, output_name):
    """从GitLab下载指定commit的文件"""
    url = f"{GITLAB_RAW_BASE}/{commit}/{file_path}"
    output_path = get_output_path(output_name)
    cmd = f'curl -sL -f "{url}" -o "{output_path}"'
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        print(f"下载失败: {url}")
        return False
    # 验证文件是否下载成功且不为空
    if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        print(f"下载失败或文件为空: {output_name}")
        return False
    return True

def load_json(filepath):
    """加载JSON文件"""
    full_path = get_output_path(filepath)
    with open(full_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def extract_avatars(avatar_data, skill_depot_data, skill_data, text_map):
    """提取角色信息"""
    skill_depot_map = {item['id']: item for item in skill_depot_data}
    skill_name_map = {item['id']: item.get('skillIcon', '') for item in skill_data}

    result = {}
    for item in avatar_data:
        item_id = item.get('id')
        if not item_id or item_id < 10000002:
            continue

        name_hash = item.get('nameTextMapHash')
        name_chs = text_map.get(str(name_hash), '')
        icon_name = item.get('iconName', '')
        side_icon_name = item.get('sideIconName', '')
        quality_type = item.get('qualityType', '')
        skill_depot_id = item.get('skillDepotId', 0)

        skill_order = []
        skills = {}
        if skill_depot_id in skill_depot_map:
            depot = skill_depot_map[skill_depot_id]
            depot_skills = depot.get('skills', [])
            energy_skill = depot.get('energySkill', 0)

            for skill_id in depot_skills:
                if skill_id and skill_id != 0:
                    skill_order.append(skill_id)
                    skills[str(skill_id)] = skill_name_map.get(skill_id, '')

            if energy_skill and energy_skill != 0:
                skill_order.append(energy_skill)
                skills[str(energy_skill)] = skill_name_map.get(energy_skill, '')

        result[str(item_id)] = {
            'Element': '',
            'SkillOrder': skill_order,
            'Skills': skills,
            'QualityType': quality_type,
            'Image': '',
            'IconName': icon_name,
            'SideIconName': side_icon_name,
            'id': item_id,
            'Icon': '',
            'ProfileIcon': '',
            'Name': name_chs
        }

    return result

def extract_reliquaries(reliquary_data, text_map):
    """提取圣遗物信息，按icon+rankLevel去重"""
    result = {}
    seen = set()

    for item in reliquary_data:
        icon = item.get('icon', '')
        rank_level = item.get('rankLevel', 0)

        key = (icon, rank_level)
        if not icon or key in seen:
            continue
        seen.add(key)

        item_id = item.get('id')
        name_hash = item.get('nameTextMapHash')
        set_id = item.get('setId', 0)
        equip_type = item.get('equipType', '')
        name_chs = text_map.get(str(name_hash), '')

        result[str(item_id)] = {
            'id': item_id,
            'icon': icon,
            'nameTextMapHash': name_hash,
            'Name': name_chs,
            'setId': set_id,
            'equipType': equip_type,
            'rankLevel': rank_level
        }

    return result

def extract_profile_pictures(profile_data):
    """提取头像信息"""
    result = {}
    for item in profile_data:
        item_id = item.get('id')
        icon_path = item.get('iconPath', '')
        if item_id and icon_path:
            result[str(item_id)] = {
                'id': item_id,
                'iconPath': icon_path
            }
    return result

def extract_weapons(weapon_data, text_map):
    """提取武器信息"""
    result = {}
    for item in weapon_data:
        item_id = item.get('id')
        icon = item.get('icon', '')
        name_hash = item.get('nameTextMapHash')
        rank_level = item.get('rankLevel', 0)
        name_chs = text_map.get(str(name_hash), '')

        if item_id and icon:
            result[str(item_id)] = {
                'name': name_chs,
                'icon': icon,
                'rarity': rank_level
            }
    return result

def compare_by_id(old_data, new_data):
    """比较两个版本，返回新增的（按ID）"""
    old_ids = set(old_data.keys())
    new_items = {}
    for item_id, item in new_data.items():
        if item_id not in old_ids:
            new_items[item_id] = item
    return new_items

def compare_reliquaries(old_data, new_data):
    """比较两个版本的圣遗物，返回新增的"""
    old_icons = {(item['icon'], item['rankLevel']) for item in old_data.values()}
    new_items = {}
    for item_id, item in new_data.items():
        key = (item['icon'], item['rankLevel'])
        if key not in old_icons:
            new_items[item_id] = item
    return new_items

def main():
    # 支持命令行参数或交互式输入
    if len(sys.argv) >= 2:
        old_commit = sys.argv[1]
        new_commit = sys.argv[2] if len(sys.argv) > 2 else "master"
    else:
        print("=" * 50)
        print("  原神数据 Diff 工具")
        print("=" * 50)
        print("\n请输入旧版本的 commit id:")
        old_commit = input("> ").strip()
        if not old_commit:
            print("错误: commit id 不能为空")
            input("\n按回车键退出...")
            sys.exit(1)

        print("\n请输入新版本的 commit id (直接回车默认为 master):")
        new_commit = input("> ").strip()
        if not new_commit:
            new_commit = "master"

    print(f"比较: {old_commit} -> {new_commit}")

    # 下载旧版本文件
    print(f"\n下载旧版本 ({old_commit}) 数据...")
    old_files = [
        (AVATAR_PATH, "old_avatar.json"),
        (AVATAR_SKILL_DEPOT_PATH, "old_skill_depot.json"),
        (AVATAR_SKILL_PATH, "old_skill.json"),
        (RELIQUARY_PATH, "old_reliquary.json"),
        (PROFILE_PICTURE_PATH, "old_profile.json"),
        (WEAPON_PATH, "old_weapon.json"),
        (TEXTMAP_PATH, "old_textmap.json"),
    ]
    for file_path, output_name in old_files:
        if not download_file(old_commit, file_path, output_name):
            print(f"\n错误: 无法下载旧版本文件，请检查 commit id 是否正确")
            if len(sys.argv) < 2:
                input("\n按回车键退出...")
            sys.exit(1)

    # 下载新版本文件
    print(f"下载新版本 ({new_commit}) 数据...")
    new_files = [
        (AVATAR_PATH, "new_avatar.json"),
        (AVATAR_SKILL_DEPOT_PATH, "new_skill_depot.json"),
        (AVATAR_SKILL_PATH, "new_skill.json"),
        (RELIQUARY_PATH, "new_reliquary.json"),
        (PROFILE_PICTURE_PATH, "new_profile.json"),
        (WEAPON_PATH, "new_weapon.json"),
        (TEXTMAP_PATH, "new_textmap.json"),
    ]
    for file_path, output_name in new_files:
        if not download_file(new_commit, file_path, output_name):
            print(f"\n错误: 无法下载新版本文件，请检查 commit id 是否正确")
            if len(sys.argv) < 2:
                input("\n按回车键退出...")
            sys.exit(1)

    # 加载数据
    print("\n处理数据...")
    old_avatar = load_json("old_avatar.json")
    old_skill_depot = load_json("old_skill_depot.json")
    old_skill = load_json("old_skill.json")
    old_reliquary = load_json("old_reliquary.json")
    old_profile = load_json("old_profile.json")
    old_weapon = load_json("old_weapon.json")
    old_textmap = load_json("old_textmap.json")

    new_avatar = load_json("new_avatar.json")
    new_skill_depot = load_json("new_skill_depot.json")
    new_skill = load_json("new_skill.json")
    new_reliquary = load_json("new_reliquary.json")
    new_profile = load_json("new_profile.json")
    new_weapon = load_json("new_weapon.json")
    new_textmap = load_json("new_textmap.json")

    # 提取数据
    old_avatar_data = extract_avatars(old_avatar, old_skill_depot, old_skill, old_textmap)
    new_avatar_data = extract_avatars(new_avatar, new_skill_depot, new_skill, new_textmap)
    old_reliquary_data = extract_reliquaries(old_reliquary, old_textmap)
    new_reliquary_data = extract_reliquaries(new_reliquary, new_textmap)
    old_profile_data = extract_profile_pictures(old_profile)
    new_profile_data = extract_profile_pictures(new_profile)
    old_weapon_data = extract_weapons(old_weapon, old_textmap)
    new_weapon_data = extract_weapons(new_weapon, new_textmap)

    print(f"旧版本: {len(old_avatar_data)} 个角色, {len(old_reliquary_data)} 个圣遗物, {len(old_profile_data)} 个头像, {len(old_weapon_data)} 个武器")
    print(f"新版本: {len(new_avatar_data)} 个角色, {len(new_reliquary_data)} 个圣遗物, {len(new_profile_data)} 个头像, {len(new_weapon_data)} 个武器")

    # 比较差异
    avatar_diff = compare_by_id(old_avatar_data, new_avatar_data)
    reliquary_diff = compare_reliquaries(old_reliquary_data, new_reliquary_data)
    profile_diff = compare_by_id(old_profile_data, new_profile_data)
    weapon_diff = compare_by_id(old_weapon_data, new_weapon_data)

    # 角色diff
    print(f"\n=== 角色 Diff ===")
    if not avatar_diff:
        print("没有发现新增的角色")
    else:
        print(f"发现 {len(avatar_diff)} 个新增角色:")
        for item_id, item in avatar_diff.items():
            quality = "5星" if item['QualityType'] == 'QUALITY_ORANGE' else "4星"
            print(f"  [{quality}] {item['Name']} (id={item['id']}, icon={item['IconName']})")

        with open(get_output_path('character.json'), 'w', encoding='utf-8') as f:
            json.dump(avatar_diff, f, ensure_ascii=False, indent=2)
        print(f"结果已保存到 character.json")

    # 圣遗物diff
    print(f"\n=== 圣遗物 Diff ===")
    if not reliquary_diff:
        print("没有发现新增的圣遗物")
    else:
        print(f"发现 {len(reliquary_diff)} 个新增圣遗物:")
        for item_id, item in reliquary_diff.items():
            print(f"  [{item['rankLevel']}星] {item['Name']} (id={item['id']}, icon={item['icon']})")

        # 保存圣遗物diff
        with open(get_output_path('reliquary_diff_output.json'), 'w', encoding='utf-8') as f:
            json.dump(reliquary_diff, f, ensure_ascii=False, indent=2)
        print(f"结果已保存到 reliquary_diff_output.json")

        # 生成 reliquary_icon.json
        reliquary_icon = {}
        for item in reliquary_diff.values():
            icon = item['icon']
            reliquary_icon[icon] = f"https://enka.network/ui/{icon}.png"

        with open(get_output_path('reliquary_icon.json'), 'w', encoding='utf-8') as f:
            json.dump(reliquary_icon, f, ensure_ascii=False, indent=2)
        print(f"结果已保存到 reliquary_icon.json")

        # 生成 loc.json
        loc = {}
        for item in reliquary_diff.values():
            name_hash = str(item['nameTextMapHash'])
            name = item['Name']
            if name_hash and name:
                loc[name_hash] = name

        with open(get_output_path('loc.json'), 'w', encoding='utf-8') as f:
            json.dump(loc, f, ensure_ascii=False, indent=2)
        print(f"结果已保存到 loc.json")

    # 头像diff
    print(f"\n=== 头像 Diff ===")
    if not profile_diff:
        print("没有发现新增的头像")
    else:
        print(f"发现 {len(profile_diff)} 个新增头像:")
        for item_id, item in profile_diff.items():
            print(f"  id={item['id']}, iconPath={item['iconPath']}")

        # 转换iconPath为enka URL
        profile_output = {}
        for item_id, item in profile_diff.items():
            profile_output[item_id] = {
                'id': item['id'],
                'iconPath': f"https://enka.network/ui/{item['iconPath']}.png"
            }

        with open(get_output_path('profile_avatar.json'), 'w', encoding='utf-8') as f:
            json.dump(profile_output, f, ensure_ascii=False, indent=2)
        print(f"结果已保存到 profile_avatar.json")

    # 武器diff
    print(f"\n=== 武器 Diff ===")
    if not weapon_diff:
        print("没有发现新增的武器")
    else:
        print(f"发现 {len(weapon_diff)} 个新增武器:")
        for item_id, item in weapon_diff.items():
            print(f"  [{item['rarity']}星] {item['name']} (id={item_id}, icon={item['icon']})")

        # 转换icon为enka URL
        weapon_output = {}
        for item_id, item in weapon_diff.items():
            weapon_output[item_id] = {
                'name': item['name'],
                'icon': f"https://enka.network/ui/{item['icon']}.png",
                'rarity': item['rarity']
            }

        with open(get_output_path('weapon.json'), 'w', encoding='utf-8') as f:
            json.dump(weapon_output, f, ensure_ascii=False, indent=2)
        print(f"结果已保存到 weapon.json")

    # 清理临时文件
    temp_files = [
        "old_avatar.json", "old_skill_depot.json", "old_skill.json",
        "old_reliquary.json", "old_textmap.json", "old_profile.json", "old_weapon.json",
        "new_avatar.json", "new_skill_depot.json", "new_skill.json",
        "new_reliquary.json", "new_textmap.json", "new_profile.json", "new_weapon.json"
    ]
    for f in temp_files:
        full_path = get_output_path(f)
        if os.path.exists(full_path):
            os.remove(full_path)

    print("\n" + "=" * 50)
    print("  完成！输出文件已保存到当前目录")
    print("=" * 50)

    # 如果是交互模式，等待用户确认
    if len(sys.argv) < 2:
        input("\n按回车键退出...")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n错误: {e}")
        input("\n按回车键退出...")
