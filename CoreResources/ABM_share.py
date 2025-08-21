from psychopy import visual, core, event, sound, gui
import random
import os
import pandas as pd

# ================= 路径配置 =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
IMAGE_BASE = os.path.join(BASE_DIR, "ABM_MBM_Images", "KDEF")
SOUND_DIR = os.path.join(BASE_DIR, "Sounds")
DATA_DIR = os.path.join(BASE_DIR, "Data")

# ================= 全局参数 =================
STIM_DURATION = 0.5    # 表情图片显示时间（秒）
PROBE_DURATION = 0.02  # 探针显示时间（秒）
TIMEOUT = 1            # 反应最长时间（秒）

def load_images(face_type, emotion):
    """统一加载虚实条件的图片路径"""
    path_map = {
        "real": {
            "neutral": "NE_real",
            "sad": "SA_real"
        },
        "virtual": {
            "neutral": "Virtual_NE",
            "sad": "Virtual_SA"
        }
    }
    emotion_path = os.path.join(IMAGE_BASE, path_map[face_type][emotion])
    images = {'F': [], 'M': []}
    
    # 验证主路径存在
    if not os.path.exists(IMAGE_BASE):
        raise FileNotFoundError(f"图片主目录缺失: {os.path.relpath(IMAGE_BASE, BASE_DIR)}")
    
    for gender in ['F', 'M']:
        gender_path = os.path.join(emotion_path, gender)
        if not os.path.exists(gender_path):
            raise FileNotFoundError(f"关键子路径缺失: {os.path.relpath(gender_path, BASE_DIR)}")
        
        images[gender] = [os.path.join(gender_path, f) 
                        for f in os.listdir(gender_path) 
                        if f.lower().endswith(('.png', '.jpg'))]
        if not images[gender]:
            raise FileNotFoundError(f"没有找到图片文件: {os.path.relpath(gender_path, BASE_DIR)}")
    return images

def init_window():
    return visual.Window(size=(1280, 720), fullscr=False, units='pix')

def save_data(data, filename):
    """实时保存数据"""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
    
    full_path = os.path.join(DATA_DIR, f"{filename}.csv")
    df = pd.DataFrame(data)
    df.to_csv(full_path, mode='a', header=not os.path.exists(full_path), index=False)

def run_dot_probe(face_type="real", condition="intervention", experiment_id="001"):
    win = init_window()
    filename = f"dot_probe_{face_type}_{condition}_{experiment_id}"
    
    # 加载声音文件
    sound_files = {
        "correct": os.path.join(SOUND_DIR, "correct.mp3"),
        "error": os.path.join(SOUND_DIR, "error.mp3")
    }
    sounds = {
        "correct": sound.Sound(sound_files["correct"]),
        "error": sound.Sound(sound_files["error"])
    }
    
    all_data = []
    
    try:
        # 清理旧数据文件
        data_file = os.path.join(DATA_DIR, f"{filename}.csv")
        if os.path.exists(data_file):
            os.remove(data_file)

        # ================= 实验说明 =================
        instructions = {
            "intervention": (
                "基于情绪识别的点探测注意力训练任务\n\n"
                "实验规则：\n"
                "1. 表情图片显示0.5秒后会出现探针\n"
                "2. 探针固定在中性表情侧\n"
                "3. 用左右方向键快速判断探针位置\n"
                "4. 请专注观察中性表情位置\n\n"
                "按空格键开始实验"
            ),
            "control": (
                "基于情绪识别的点探测注意力训练任务\n\n"
                "实验规则：\n"
                "1. 表情图片显示0.5秒后会出现探针\n"
                "2. 探针随机出现在任意一侧\n"
                "3. 用左右方向键快速判断探针位置\n\n"
                "按空格键开始实验"
            ),
            "baseline": (
                "基于情绪识别的点探测注意力任务\n\n"
                "实验规则：\n"
                "1. 表情图片显示0.5秒后会出现探针\n"
                "2. 快速判断探针位置（左/右键）\n\n"
                "按空格键开始实验"
            )
        }
        # 统一评估类说明
        for eval_cond in ["evaluation 1", "evaluation 2", "post evaluation"]:
            instructions[eval_cond] = instructions["baseline"]
            
        instr_text = visual.TextStim(win, 
                                   text=instructions[condition], 
                                   font='SimHei', 
                                   height=30, 
                                   wrapWidth=1000)
        instr_text.draw()
        win.flip()
        event.waitKeys(keyList=['space'])
        
        # ================= 实验流程 =================
        neutral_imgs = load_images(face_type, "neutral")
        sad_imgs = load_images(face_type, "sad")
        fixation = visual.TextStim(win, text="+", height=50)

        # === 关键修改：仅调整intervention/control参数 ===
        exp_params = {
            "baseline": (2, 20),
            "evaluation 1": (2, 20),
            "evaluation 2": (2, 20),
            "post evaluation": (2, 20),
            "intervention": (4, 60),  # 修改为4 blocks, 60 trials
            "control": (4, 60)        # 修改为4 blocks, 60 trials
        }
        num_blocks, trials_per_block = exp_params[condition]

        for block in range(num_blocks):
            block_data = []
            for trial in range(trials_per_block):
                if event.getKeys(keyList=['escape']):
                    raise KeyboardInterrupt
                
                # === 试次生成 ===
                left_emo, right_emo = random.choice([("neutral", "sad"), ("sad", "neutral")])
                
                # +++ 新增：记录中性刺激位置 +++
                valence_pos = "left" if left_emo == "neutral" else "right"  # 确定中性刺激位置

                # 统一选择逻辑
                left_gender = random.choice(['F', 'M'])
                left_img = visual.ImageStim(
                    win,
                    image=random.choice(neutral_imgs[left_gender] if left_emo=="neutral" else sad_imgs[left_gender]),
                    pos=(-300,0)
                )
                right_gender = random.choice(['F', 'M'])
                right_img = visual.ImageStim(
                    win,
                    image=random.choice(neutral_imgs[right_gender] if right_emo=="neutral" else sad_imgs[right_gender]),
                    pos=(300,0)
                )

                # === 探针逻辑 ===
                if condition == "intervention":
                    probe_pos = -300 if valence_pos == "left" else 300  # 直接根据valence_pos确定探针位置
                else:
                    probe_pos = random.choice([-300, 300])

                # === 刺激呈现 ===
                left_img.draw()
                right_img.draw()
                win.flip()
                core.wait(STIM_DURATION)
                
                # 显示探针并记录时间戳
                probe = visual.TextStim(win, text="+", pos=(probe_pos, 0), height=40)
                probe.draw()
                win.flip()
                probe_onset_time = core.getTime()  # 记录探针出现的时间点
                core.wait(PROBE_DURATION)
                win.flip()
                
                # === 反应收集 ===
                response = event.waitKeys(
                    keyList=['left', 'right'], 
                    maxWait=TIMEOUT, 
                    timeStamped=True,
                    clearEvents=True
                )
                
                # 统一数据处理
                resp_key = rt = correct = None
                if response:
                    resp_key = response[0][0]
                    rt = round(response[0][1] - probe_onset_time, 3)  # 从探针出现开始计算反应时
                    correct = (resp_key == "left" and probe_pos == -300) or (resp_key == "right" and probe_pos == 300)

                # === 反馈机制 ===
                if condition in ["intervention", "control"]:
                    feedback_text = ""
                    if correct:
                        feedback_text = "正确！继续关注中性表情" if condition == "intervention" else "正确"
                        if condition == "intervention":
                            sounds["correct"].play()
                    else:
                        feedback_text = "错误！请专注中性位置" if condition == "intervention" else "错误"
                        if condition == "intervention" and resp_key is not None:
                            sounds["error"].play()
                    
                    feedback = visual.TextStim(win, text=feedback_text, 
                                            font='SimHei', height=30,
                                            color='green' if correct else 'red')
                    feedback.draw()
                    win.flip()
                    core.wait(0.75)
                
                # 显示注视点
                fixation.draw()
                win.flip()
                core.wait(0.5)
                
                # 保存数据
                trial_data = {
                    "block": block+1,
                    "trial": trial+1,
                    "valence_pos": valence_pos,  # +++ 新增字段 +++
                    "probe_pos": "left" if probe_pos == -300 else "right",
                    "response": resp_key,
                    "RT": rt,
                    "correct": int(correct) if correct is not None else 0,
                    "timeout": int(not response)
                }
                block_data.append(trial_data)
                all_data.append(trial_data)
                save_data([trial_data], filename)

            # === 统一block间提示 ===
            if block < num_blocks - 1:
                if condition in ["baseline", "evaluation 1", "evaluation 2", "post evaluation"]:
                    prompt_text = "按空格键继续"
                else:
                    accuracy = sum(t['correct'] for t in block_data) / trials_per_block * 100
                    prompt_text = f"阶段 {block+1} 准确率：{accuracy:.1f}%\n"
                    prompt_text += "继续保持专注！" if condition == "intervention" else "请继续保持"
                
                prompt = visual.TextStim(win, text=prompt_text, 
                                       font='SimHei', height=40,
                                       color='white')
                prompt.draw()
                win.flip()
                event.waitKeys(keyList=['space'])

        # === 统一完成提示 ===
        completion_texts = {
            "baseline": "教学已完成，准备进入正式实验～",
            "intervention": "该项任务已完成，感谢您的参与！",
            "control": "该项任务已完成，感谢您的参与！",
            "evaluation 1": "评估阶段一已完成",
            "evaluation 2": "评估阶段二已完成", 
            "post evaluation": "最终评估已完成"
        }
        end_screen = visual.TextStim(win, 
                                   text=completion_texts[condition], 
                                   font='SimHei', 
                                   height=40,
                                   color='yellow')
        end_screen.draw()
        win.flip()
        core.wait(2)

    except Exception as e:
        print(f"实验运行异常: {str(e)}")
        win.close()
    finally:
        save_data(all_data, filename + "_full")
        win.close()

if __name__ == "__main__":
    config = {
        "face_type": ["real", "virtual"],
        "condition": ["baseline", "intervention", "control", 
                     "evaluation 1", "evaluation 2", "post evaluation"],
        "experiment_id": "001"
    }
    dlg = gui.DlgFromDict(config, title="实验设置", 
                        order=["experiment_id", "face_type", "condition"])
    
    if dlg.OK:
        run_dot_probe(**config)
    else:
        print("实验已取消")