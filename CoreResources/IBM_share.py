from psychopy import gui, visual, core, event, sound
import os
import pandas as pd
import random
import numpy as np
from collections import defaultdict

# ========================
# 全局配置
# ========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # 核心路径
IMAGE_DIR = os.path.join(BASE_DIR, "IBM_Images")       # 图片资源
SOUND_DIR = os.path.join(BASE_DIR, "Sounds")          # 音频资源
DATA_DIR = os.path.join(BASE_DIR, "Data")              # 数据存储

# 创建必要目录
os.makedirs(DATA_DIR, exist_ok=True)

# ========================
# 音效加载（相对路径）
# ========================
correct_sound = sound.Sound(os.path.join(SOUND_DIR, "correct.mp3"))
error_sound = sound.Sound(os.path.join(SOUND_DIR, "error.mp3"))

# ========================
# GUI输入
# ========================
info = {
    "被试编号": "",
    "实验条件": ["baseline", "intervention", "control", 
              "evaluation 1", "evaluation 2", "post evaluation"],
    "实验材料": ["real", "virtual"]
}
dlg = gui.DlgFromDict(info, title="实验参数设置", 
                     order=["被试编号", "实验条件", "实验材料"])
if not dlg.OK:
    core.quit()

# ========================
# 窗口设置
# ========================
win = visual.Window(
    fullscr=False,
    color="black",
    units="height",
    size=(1920, 1080)
)

# ========================
# 实验参数跟踪
# ========================
image_stats = defaultdict(lambda: {
    'correct_count': 0,
    'response_times': [],
    'final_correct_time': None,
    'appear_count': 0
})

# ========================
# 路径配置函数（相对路径）
# ========================
def get_image_paths(condition, material):
    """根据条件返回对应的图片路径列表"""
    config = {
        "baseline": {"real": ["RAF01", "RAM02"], "virtual": ["VAF01", "VAM02"]},
        "evaluation 1": {"real": ["RAF01", "RAM02"], "virtual": ["VAF01", "VAM02"]},
        "evaluation 2": {"real": ["RAF01", "RAM02"], "virtual": ["VAF01", "VAM02"]},
        "post evaluation": {"real": ["RAF01", "RAM02"], "virtual": ["VAF01", "VAM02"]},
        "other": {"real": ["RAF03", "RAF07", "RAM04", "RAM07"], 
                "virtual": ["VAF03", "VAF07", "VAM04", "VAM07"]}
    }
    
    # 获取文件夹配置
    if condition in config:
        folders = config[condition][material]
    else:
        folders = config["other"][material]
    
    paths = []
    for f in folders:
        # 构建完整路径
        gender_folder = "Female" if f.startswith(("RAF", "VAF")) else "Male"
        type_folder = "Real" if material == "real" else "Virtual"
        full_path = os.path.join(IMAGE_DIR, type_folder, gender_folder, f)
        
        # 路径验证
        if not os.path.exists(full_path):
            raise FileNotFoundError(f"关键路径缺失: {os.path.relpath(full_path, BASE_DIR)}")
        
        # 生成所有帧路径
        paths += [os.path.join(full_path, f"frame_{i:02d}.jpg") for i in range(15)]
    
    return paths

# ========================
# 文字刺激生成
# ========================
def create_text(text, y=0, color="white"):
    return visual.TextStim(win, text=text, font="SimHei", 
                          height=0.05, pos=(0, y), color=color, wrapWidth=1.8)

# ========================
# 新版平衡点计算
# ========================
def calculate_balance(trial_responses):
    """计算平衡点：(悲伤反应次数/2) + 1"""
    total_left = sum(1 for resp in trial_responses if resp == "left")
    balance = (total_left // 2) + 1
    return max(1, min(balance, 15))  # 确保在1-15范围内

# ========================
# 实验任务实现
# ========================
def baseline_evaluation_task(condition, material):
    # 初始化参数
    all_images = get_image_paths(condition, material)
    trial_responses = []
    trial_data_cache = []
    
    # 任务说明
    create_text("情绪判断任务\n\n左键：负性情绪\n下键：中性情绪\n右键：正性情绪\n\n按空格键开始").draw()
    win.flip()
    event.waitKeys(keyList=["space"])
    
    # 两个轮次实验（共30试次）
    for block in range(2):
        block_images = random.sample(all_images, 15)
        
        for img_path in block_images:
            img = visual.ImageStim(win, img_path, size=0.6, pos=(0, 0.1))
            img.draw()
            win.flip()
            
            timer = core.Clock()
            keys = event.waitKeys(keyList=["left", "down", "right"], timeStamped=timer)
            key, rt = keys[0]
            trial_responses.append(key)
            
            frame = int(os.path.basename(img_path).split("_")[1].split(".")[0])
            trial_data_cache.append({
                "phase": condition,
                "block": block+1,
                "image": img_path,
                "frame": frame,
                "response": key,
                "rt": rt,
                "correct": None
            })
        
        if block == 0:
            create_text("第1轮完成，按空格继续第二轮").draw()
            win.flip()
            event.waitKeys(keyList=["space"])
    
    final_balance = calculate_balance(trial_responses)
    
    for data in trial_data_cache:
        data["final_balance_point"] = final_balance
        save_trial(data, is_training=False)
    
    end_text_map = {
        "evaluation 1": f"评估阶段1已结束\n平衡点：{final_balance}",
        "evaluation 2": f"评估阶段2已结束\n平衡点：{final_balance}",
        "post evaluation": f"最终评估阶段已结束\n平衡点：{final_balance}",
        "baseline": f"初始平衡点：{final_balance}\n请告知实验人员，按空格退出"
    }
    end_text = end_text_map.get(condition, "任务完成")
    create_text(end_text).draw()
    win.flip()
    event.waitKeys(keyList=["space"])

def training_task(condition, material, balance_point):
    current_balance = balance_point - 2 if condition == "intervention" else balance_point
    
    create_text("情绪判断任务\n\n左键：负性情绪\n下键：中性情绪\n右键：正性情绪\n\n按空格键开始").draw()
    win.flip()
    event.waitKeys(keyList=["space"])
    
    # 生成全局试次池
    all_images = get_image_paths(condition, material)
    image_pool = all_images * 2
    random.shuffle(image_pool)
    
    # 分割为4个block
    blocks = [image_pool[i*30:(i+1)*30] for i in range(4)]
    
    for block_num, block_images in enumerate(blocks, 1):
        block_first_correct = 0
        
        for img_path in block_images:
            if image_stats[img_path]['appear_count'] >= 2:
                continue
                
            first_attempt = True
            while True:
                img = visual.ImageStim(win, img_path, size=0.6, pos=(0, 0.1))
                img.draw()
                win.flip()
                
                frame = int(os.path.basename(img_path).split("_")[1].split(".")[0])
                correct_key = "left" if frame < current_balance else \
                            "down" if frame == current_balance else "right"
                
                timer = core.Clock()
                keys = event.waitKeys(keyList=["left", "down", "right", "q"], timeStamped=timer)
                key, rt = keys[0]
                
                if key == "q":
                    win.close()
                    core.quit()
                
                if first_attempt:
                    if key == correct_key:
                        block_first_correct += 1
                    first_attempt = False
                
                is_correct = (key == correct_key)
                image_stats[img_path]['correct_count'] += int(is_correct)
                image_stats[img_path]['response_times'].append(rt)
                image_stats[img_path]['appear_count'] += 1
                if is_correct:
                    image_stats[img_path]['final_correct_time'] = rt
                
                trial_data = {
                    "phase": condition,
                    "block": block_num,
                    "image": img_path,
                    "frame": frame,
                    "balance_point": current_balance,
                    "correct_key": correct_key,
                    "response": key,
                    "rt": rt,
                    "correct": is_correct
                }
                save_trial(trial_data)
                
                feedback_text = create_text("", y=0.3)
                if is_correct:
                    correct_sound.play()
                    feedback_text.text = "正确"
                    feedback_text.color = "green"
                else:
                    error_sound.play()
                    feedback_text.text = "错误，请重试"
                    feedback_text.color = "red"
                
                feedback_text.draw()
                win.flip()
                core.wait(0.5 if is_correct else 1.5)
                
                if condition in ["intervention", "control"] and not is_correct:
                    continue
                else:
                    break
        
        accuracy = block_first_correct / 30
        text = f"已完成第{block_num}/4部分\n首次正确率：{accuracy:.1%}"
        if condition == "intervention":
            text += "\n您表现得非常出色！"
        create_text(text).draw()
        win.flip()
        event.waitKeys(keyList=["space"])
    
    create_text("任务完成，感谢参与！").draw()
    win.flip()
    core.wait(2)

# ========================
# 数据记录（相对路径）
# ========================
def save_trial(data, is_training=True):
    filename = f"FIBM_{data['phase']}_{info['实验材料']}_{info['被试编号']}.csv"
    full_path = os.path.join(DATA_DIR, filename)
    
    record = {
        "subject": info["被试编号"],
        "condition": info["实验条件"],
        "material": info["实验材料"],
        "phase": data["phase"],
        "block": data["block"],
        "image_name": os.path.basename(data["image"]),
        "folder": os.path.basename(os.path.dirname(data["image"])),
        "gender": "female" if "AF" in data["image"] else "male",
        "frame": data["frame"],
        "response": data["response"],
        "rt_ms": round(data["rt"]*1000, 1),
        "timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
        "final_balance_point": data.get("final_balance_point", None),
        "appear_count": image_stats[data["image"]]['appear_count']
    }
    
    if is_training:
        record.update({
            "balance_point": data["balance_point"],
            "correct_key": data["correct_key"],
            "is_correct": data["correct"],
            "total_correct": image_stats[data["image"]]['correct_count'],
            "attempt_times": len(image_stats[data["image"]]['response_times']),
            "final_correct_time": image_stats[data["image"]]['final_correct_time'],
            "all_response_times": ";".join(map(str, image_stats[data["image"]]['response_times']))
        })
    
    write_header = not os.path.exists(full_path)
    pd.DataFrame([record]).to_csv(
        full_path, 
        mode="a", 
        header=write_header, 
        index=False, 
        encoding="utf_8_sig"
    )

# ========================
# 主程序
# ========================
if __name__ == "__main__":
    create_text("基于面部表情的情绪解释训练").draw()
    win.flip()
    core.wait(1)
    
    if info["实验条件"] in ["baseline", "evaluation 1", "evaluation 2", "post evaluation"]:
        baseline_evaluation_task(info["实验条件"], info["实验材料"])
    else:
        dlg = gui.Dlg(title="平衡点输入")
        dlg.addField("初始平衡点（1-15）:", tip="请输入数字")
        res = dlg.show()
        if dlg.OK and res[0].isdigit():
            input_balance = int(res[0])
            if 1 <= input_balance <= 15:
                training_task(info["实验条件"], info["实验材料"], input_balance)
            else:
                create_text("平衡点必须在1-15范围内").draw()
                win.flip()
                core.wait(2)
    
    win.close()