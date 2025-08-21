from psychopy import visual, core, event, sound, gui
import random
import os
import pandas as pd

# ================= 路径配置 =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
IMAGE_DIR = os.path.join(BASE_DIR, "ABM_MBM_Images", "KDEF")
SOUND_DIR = os.path.join(BASE_DIR, "Sounds")
DATA_DIR = os.path.join(BASE_DIR, "Data")

# ================= 全局参数 =================
FIXATION_TIME = 0.8  # 注视点持续时间

def load_images(face_type, emotion):
    """加载按性别分类的图片路径"""
    path_map = {
        "real": {
            "neutral": "NE_real",
            "sad": "SA_real",
            "happy": "HA_real"
        },
        "virtual": {
            "neutral": "Virtual_NE", 
            "sad": "Virtual_SA",
            "happy": "Virtual_HA"
        }
    }
    emotion_path = os.path.join(IMAGE_DIR, path_map[face_type][emotion])
    images = {'F': [], 'M': []}
    
    # 验证路径存在性
    if not os.path.exists(emotion_path):
        raise FileNotFoundError(f"表情路径不存在: {os.path.relpath(emotion_path, BASE_DIR)}")
    
    for gender in ['F', 'M']:
        gender_path = os.path.join(emotion_path, gender)
        if not os.path.exists(gender_path):
            raise FileNotFoundError(f"性别路径缺失: {os.path.relpath(gender_path, BASE_DIR)}")
        
        images[gender] = [os.path.join(gender_path, f) 
                         for f in os.listdir(gender_path) 
                         if f.lower().endswith(('.png', '.jpg'))]
        if not images[gender]:
            raise FileNotFoundError(f"无有效图片: {os.path.relpath(gender_path, BASE_DIR)}")
    return images

def init_window():
    """初始化窗口并创建图形对象"""
    win = visual.Window(size=(1280, 720), fullscr=False, units='pix')
    
    # 预创建所有图形对象
    win.progress_bar = visual.Rect(win, width=200, height=20, pos=(500, 360), fillColor='gray')
    win.progress_fill = visual.Rect(win, width=0, height=18, pos=(-400, 360), fillColor='green')
    win.progress_text = visual.TextStim(win, text="", pos=(500, 380), height=20)
    win.quit_button = visual.TextStim(win, text="按Q退出", pos=(550, 400), color='red')
    
    return win

def draw_progress(win, current, total):
    """绘制进度条和退出按钮"""
    progress_width = 200 * (current / total)
    win.progress_fill.width = progress_width
    win.progress_text.text = f"{current}/{total}"
    win.quit_button.draw()
    win.progress_bar.draw()
    win.progress_fill.draw()
    win.progress_text.draw()
    win.flip()

def save_data(data, filename):
    """实时保存数据"""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
    
    full_path = os.path.join(DATA_DIR, f"{filename}.csv")
    df = pd.DataFrame(data)
    df.to_csv(full_path, mode='a', header=not os.path.exists(full_path), index=False)

def show_block_feedback(win, condition, block_num, total_blocks, accuracy, avg_rt):
    """显示区块结束后的反馈"""
    # 最终区块处理
    if block_num == total_blocks - 1:
        completion_map = {
            "evaluation 1": "评估阶段一已结束",
            "evaluation 2": "评估阶段二已结束", 
            "post evaluation": "后测评估已结束",
            "baseline": "教学阶段已完成",
            "intervention": "训练任务已完成\n感谢您的参与！",
            "control": "该组任务已完成\n感谢您的参与！"
        }
        text = visual.TextStim(win, 
                             text=completion_map[condition],
                             font='SimHei',
                             height=40,
                             color='yellow')
        text.draw()
        win.flip()
        core.wait(2)
        return True
    
    # 中间区块反馈
    feedback_text = ""
    if condition == "intervention":
        feedback_text = f"阶段 {block_num+1} 结果\n正确率: {accuracy:.1%}\n平均反应时: {avg_rt:.0f}ms\n\n表现很好，继续保持！"
    elif condition == "control":
        feedback_text = f"阶段 {block_num+1} 结果\n正确率: {accuracy:.1%}\n平均反应时: {avg_rt:.0f}ms"
    else:
        feedback_map = {
            "baseline": f"阶段 {block_num+1} 完成",
            "evaluation 1": "评估阶段一（进行中）",
            "evaluation 2": "评估阶段二（进行中）",
            "post evaluation": "后测评估（进行中）"
        }
        feedback_text = feedback_map[condition]
    
    text = visual.TextStim(win, 
                         text=f"{feedback_text}\n\n按空格继续", 
                         font='SimHei',
                         height=40)
    text.draw()
    win.flip()
    return 'space' in event.waitKeys(keyList=['space'])

def run_nback(face_type="real", condition="intervention", experiment_id="001"):
    """基于情绪识别的2-back记忆训练任务"""
    try:
        # 初始化
        win = init_window()
        timer = core.Clock()
        data = []
        
        # 加载音频文件
        sound_files = {
            "correct": os.path.join(SOUND_DIR, "correct.mp3"),
            "error": os.path.join(SOUND_DIR, "error.mp3")
        }
        sounds = {
        "correct": sound.Sound(sound_files["correct"]),
        "error": sound.Sound(sound_files["error"])
    }
        # 验证音频文件存在
        for key, path in sound_files.items():
            if not os.path.exists(path):
                raise FileNotFoundError(f"音频文件缺失: {os.path.relpath(path, BASE_DIR)}")
        
        audio_correct = sound.Sound(sound_files["correct"])
        audio_error = sound.Sound(sound_files["error"])
        
        # ===== 实验说明 =====
        instructions_map = {
            "intervention": (
                "基于情绪识别的2-back记忆训练任务\n\n"
                "实验规则：\n"
                "1. 判断当前表情是否与倒数第二张相同\n"
                "2. 相同按→键，不同按←键\n"
                "3. 会提供即时反馈\n\n"
                "按空格键开始"
            ),
            "control": (
                "基于情绪识别的2-back记忆任务\n\n"
                "实验规则：\n"
                "1. 判断当前表情是否与倒数第二张相同\n"
                "2. 相同按→键，不同按←键\n\n"
                "按空格键开始"
            ),
            "baseline": (
                "基础2-back记忆任务\n\n"
                "实验规则：\n"
                "1. 判断当前表情是否与倒数第二张相同\n"
                "2. 相同按→键，不同按←键\n\n"
                "按空格键开始"
            )
        }
        # 扩展评估类说明
        for eval_cond in ["evaluation 1", "evaluation 2", "post evaluation"]:
            instructions_map[eval_cond] = instructions_map["baseline"]
            
        instr_text = visual.TextStim(win, 
                                   text=instructions_map[condition], 
                                   font='SimHei', 
                                   height=30, 
                                   wrapWidth=1000)
        instr_text.draw()
        win.flip()
        event.waitKeys(keyList=['space'])

        # ===== 参数设置 =====
        round_config = {
            "intervention": {"blocks": 4, "trials": 30},
            "control": {"blocks": 4, "trials": 30},
            "baseline": {"blocks": 2, "trials": 20},
            "evaluation 1": {"blocks": 2, "trials": 20},
            "evaluation 2": {"blocks": 2, "trials": 20},
            "post evaluation": {"blocks": 2, "trials": 20}
        }
        cfg = round_config[condition]

        # ===== 主流程 =====
        for block_num in range(cfg["blocks"]):
            sequence = []
            block_data = []
            
            # 生成刺激序列（性别平衡）
            for _ in range(cfg["trials"]):
                emo = random.choice(["happy", "neutral", "sad"])
                gender = random.choice(['F', 'M'])
                img_path = random.choice(load_images(face_type, emo)[gender])
                sequence.append((visual.ImageStim(win, image=img_path), emo, gender))

            # 单个区块流程
            for trial_idx, (img, emo, gender) in enumerate(sequence):
                if 'q' in event.getKeys(keyList=['q']):
                    raise KeyboardInterrupt
                
                # 显示刺激
                img.draw()
                draw_progress(win, trial_idx+1, cfg["trials"])
                
                # 获取反应
                response = None
                trial_start = timer.getTime()
                while timer.getTime() - trial_start < 2.0:
                    keys = event.getKeys(keyList=['left', 'right', 'q'], timeStamped=timer)
                    if keys:
                        if keys[0][0] == 'q':
                            raise KeyboardInterrupt
                        response = (keys[0][0], keys[0][1] - trial_start)
                        break
                
                # 判断逻辑
                is_target = (trial_idx >= 2) and (sequence[trial_idx-2][1] == emo)
                correct = is_target == (response[0] == 'right') if response else False
                
                # 记录数据
                trial_data = {
                    "condition": condition,
                    "block": block_num+1,
                    "trial": trial_idx+1,
                    "emotion": emo,
                    "gender": gender,
                    "is_target": is_target,
                    "response": response[0] if response else None,
                    "RT": response[1]*1000 if response else None,
                    "correct": correct
                }
                block_data.append(trial_data)
                data.append(trial_data)
                save_data([trial_data], f"nback_{face_type}_{condition}_{experiment_id}")
                
                # 显示注视点
                fixation = visual.TextStim(win, text="+", height=50)
                fixation.draw()
                win.flip()
                core.wait(FIXATION_TIME)
                
                # 即时反馈（仅干预组）
                if condition == "intervention" and response:
                    feedback_text = visual.TextStim(win, 
                                                  text="正确！" if correct else "错误！", 
                                                  color='green' if correct else 'red',
                                                  font='SimHei')
                    feedback_text.draw()
                    (audio_correct if correct else audio_error).play()
                    win.flip()
                    core.wait(0.5)

            # 计算区块统计
            correct_trials = [t for t in block_data if t["correct"]]
            accuracy = len(correct_trials) / len(block_data) if block_data else 0
            rt_list = [t["RT"] for t in block_data if t["RT"] is not None]
            avg_rt = sum(rt_list)/len(rt_list) if rt_list else 0

            # 显示区块反馈
            if not show_block_feedback(win, condition, block_num, cfg["blocks"], accuracy, avg_rt):
                break

    except KeyboardInterrupt:
        print("用户主动退出...")
    finally:
        save_data(data, f"nback_{face_type}_{condition}_{experiment_id}_full")
        win.close()

if __name__ == "__main__":
    # 实验设置对话框
    config = {
        "face_type": ["real", "virtual"],
        "condition": ["baseline", "intervention", "control", 
                     "evaluation 1", "evaluation 2", "post evaluation"],
        "experiment_id": "001"
    }
    dlg = gui.DlgFromDict(config, title="实验设置", 
                        order=["face_type", "condition", "experiment_id"],
                        tip={
                            "face_type": "选择表情类型", 
                            "condition": "选择实验条件", 
                            "experiment_id": "输入实验编号"
                        })
    
    if dlg.OK:
        run_nback(**config)
    else:
        print("实验已取消")