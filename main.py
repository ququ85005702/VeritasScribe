#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
带翻译功能的文字提取水印工具
集成Small100翻译模型，支持英译中
"""

import sys
import os

# 添加small100目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'small100'))

try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox
    import win32gui
    import win32con
    import win32api
    from PIL import Image, ImageGrab, ImageDraw
    import pytesseract
    import pyperclip
    import threading
    import time
    import torch
    from transformers import M2M100ForConditionalGeneration
    from small100.tokenization_small100 import SMALL100Tokenizer
    
    TRANSLATION_AVAILABLE = True
    print("所有依赖库加载成功")
    
except ImportError as e:
    print(f"依赖库导入失败: {e}")
    print("翻译功能将不可用")
    # 仍然导入基本功能
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox
    import win32gui
    import win32con
    import win32api
    from PIL import Image, ImageGrab, ImageDraw
    import pytesseract
    import pyperclip
    import threading
    import time
    TRANSLATION_AVAILABLE = False


class WatermarkWithTranslation:
    def __init__(self):
        self.root = tk.Tk()
        self.setup_window()
        self.create_widgets()
        self.setup_drag()
        
        # 设置Tesseract路径
        self.setup_tesseract()
        
        # 初始化翻译器
        self.translator = None
        self.translated_text = ""
        self.translation_enabled = False
        
        if TRANSLATION_AVAILABLE:
            self.setup_translator()
    
    def setup_window(self):
        """设置窗口属性"""
        self.root.title("带翻译功能的文字提取水印")
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.attributes('-alpha', 0.3)
        
        # 设置窗口初始位置和大小
        self.window_width = 600
        self.window_height = 500
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = screen_width - self.window_width - 220
        y = screen_height - self.window_height - 220
        
        self.root.geometry(f"{self.window_width}x{self.window_height}+{x}+{y}")
        
        # 设置窗口样式为透明背景
        self.root.attributes('-transparentcolor', 'white')
        self.root.configure(bg='white')
        
        # 缩放相关变量
        self.resize_mode = False
        self.resize_handle = None
        self.start_x = 0
        self.start_y = 0
        self.start_width = 0
        self.start_height = 0
        self.start_window_x = 0
        self.start_window_y = 0
        
    def setup_tesseract(self):
        """设置Tesseract路径"""
        tesseract_path = r"F:\tool\ocr\tesseract.exe"
        
        if os.path.exists(tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
            print(f"使用Tesseract: {tesseract_path}")
        else:
            print(f"错误: Tesseract路径不存在: {tesseract_path}")
    
    def setup_translator(self):
        """设置翻译器"""
        if not TRANSLATION_AVAILABLE:
            return
        
        try:
            print("正在初始化翻译模型...")
            # 加载tokenizer
            self.tokenizer = SMALL100Tokenizer.from_pretrained("./small100")
            
            # 加载模型
            self.model = M2M100ForConditionalGeneration.from_pretrained("./small100")
            
            # 设置目标语言为中文
            self.tokenizer.tgt_lang = "zh"
            
            # 如果有GPU可用，使用GPU
            if torch.cuda.is_available():
                self.model = self.model.to('cuda')
                print("翻译模型已加载到GPU")
            else:
                print("翻译模型已加载到CPU")
            
            self.translation_enabled = True
            print("翻译模型初始化完成")
            
        except Exception as e:
            print(f"翻译模型加载失败: {e}")
            self.translation_enabled = False
    
    def create_widgets(self):
        """创建界面组件"""
        # 创建主框架
        self.main_frame = tk.Frame(self.root, bg='white')
        self.main_frame.pack(fill='both', expand=True)
        
        # 创建灰色水印蒙版
        self.watermark_label = tk.Label(
            self.main_frame,
            text="右键提取文字并翻译",
            bg='gray70',
            relief='flat',
            font=('Microsoft YaHei', 12)
        )
        self.watermark_label.pack(expand=True, fill='both')
        
        # 创建文本显示框架（初始隐藏）
        self.text_frame = tk.Frame(self.root, bg='gray70')
        
        # 创建文本显示区域
        self.text_display = scrolledtext.ScrolledText(
            self.text_frame,
            wrap=tk.WORD,
            width=50,
            height=20,
            font=('Microsoft YaHei', 11, 'bold'),
            fg='black',
            bg='gray70',
            relief='flat',
            bd=0,
            highlightthickness=0,
            selectbackground='#404040',
            selectforeground='white',
            insertbackground='black',
            exportselection=True
        )
        self.text_display.pack(expand=True, fill='both', padx=5, pady=5)
        
        # 创建右键菜单
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="提取文字", command=self.extract_text)
        
        if TRANSLATION_AVAILABLE:
            self.translate_menu_item = self.context_menu.add_command(label="翻译为中文", command=self.translate_text)
        
        self.context_menu.add_separator()
        self.context_menu.add_command(label="复制文本", command=self.copy_text)
        self.context_menu.add_command(label="清除文本", command=self.clear_text)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="关闭", command=self.close_app)
        self.context_menu.add_separator()
        self.resize_menu_item = self.context_menu.add_command(label="缩放", command=self.toggle_resize_mode)
        self.context_menu.add_command(label="完成缩放", command=self.exit_resize_mode)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="透明度调节", command=self.show_opacity_slider)
        
        # 创建画布用于绘制调整边框（初始隐藏）
        self.canvas = tk.Canvas(
            self.root,
            bg='white',  # 使用白色背景，与透明色一致
            highlightthickness=0,
            width=1,
            height=1
        )
        
        # 绑定事件
        self.root.bind('<Button-3>', self.show_context_menu)
        self.root.bind('<Button-1>', self.on_left_click)
        self.root.bind('<Control-c>', self.copy_text)
        self.root.bind('<Escape>', self.exit_resize_mode)  # ESC键退出缩放
        self.root.bind('<Return>', self.exit_resize_mode)  # Enter键退出缩放
        
        # 变量
        self.extracted_text = ""
        self.is_extracting = False
        self.text_mode = False
        self.opacity = 0.3
        
        # 绑定画布事件
        self.canvas.bind('<Motion>', self.on_canvas_motion)
        self.canvas.bind('<Button-1>', self.on_canvas_click)
        self.canvas.bind('<B1-Motion>', self.on_canvas_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_canvas_release)
        
        # 绑定文本显示区域的拖动事件（没有选中文字时允许拖动）
        self.text_display.bind('<Button-1>', self.on_text_click)
        self.text_display.bind('<B1-Motion>', self.on_text_drag)
        self.text_display.bind('<ButtonRelease-1>', self.stop_drag)
    
    def setup_drag(self):
        """设置拖动功能"""
        self.drag_start_x = 0
        self.drag_start_y = 0
        
        self.watermark_label.bind('<Button-1>', self.on_label_click)
        self.watermark_label.bind('<B1-Motion>', self.on_drag)
        self.watermark_label.bind('<ButtonRelease-1>', self.stop_drag)
    
    def extract_text(self):
        """提取文字"""
        if self.is_extracting:
            return
        
        # 获取窗口位置和大小
        window_x = self.root.winfo_x()
        window_y = self.root.winfo_y()
        window_width = self.root.winfo_width()
        window_height = self.root.winfo_height()
        
        # 隐藏窗口以便截图
        self.root.withdraw()
        time.sleep(0.2)
        
        try:
            screenshot = ImageGrab.grab(bbox=(window_x, window_y, window_x + window_width, window_y + window_height))
            self.is_extracting = True
            threading.Thread(target=self.perform_ocr, args=(screenshot,), daemon=True).start()
        except Exception as e:
            messagebox.showerror("错误", f"截图失败: {str(e)}")
            self.root.deiconify()
            self.is_extracting = False
    
    def perform_ocr(self, image):
        """执行OCR识别"""
        try:
            if image.mode != 'L':
                image = image.convert('L')
            
            # 尝试多种语言配置
            text = ""
            try:
                text = pytesseract.image_to_string(image, lang='chi_sim+eng')
            except:
                try:
                    text = pytesseract.image_to_string(image, lang='chi_sim')
                except:
                    text = pytesseract.image_to_string(image, lang='eng')
            
            self.root.after(0, self.display_extracted_text, text.strip())
            
        except Exception as e:
            error_msg = f"OCR识别失败: {str(e)}"
            self.root.after(0, lambda msg=error_msg: messagebox.showerror("错误", msg))
        finally:
            self.is_extracting = False
            self.root.after(0, self.root.deiconify)
    
    def display_extracted_text(self, text):
        """显示提取的文字"""
        self.extracted_text = text
        
        if text:
            self.switch_to_text_mode()
            self.text_display.delete(1.0, tk.END)
            self.text_display.insert(1.0, text)
            self.watermark_label.config(text=f"已提取 {len(text)} 个字符 - 可看到背景")
            
            # 提取文字后提高透明度，让背景更清晰可见
            self.root.attributes('-alpha', 0.85)  # 设置为85%透明度
        else:
            messagebox.showinfo("提示", "未识别到文字")
    
    def translate_text(self):
        """翻译文字为中文"""
        if not self.extracted_text:
            messagebox.showinfo("提示", "请先提取文字")
            return
        
        if not self.translation_enabled:
            messagebox.showerror("错误", "翻译功能不可用")
            return
        
        threading.Thread(target=self.perform_translation, args=(self.extracted_text,), daemon=True).start()
    
    def perform_translation(self, text):
        """执行翻译"""
        try:
            print("正在翻译...")
            
            encoded_text = self.tokenizer(
                text, 
                return_tensors="pt", 
                padding=True, 
                truncation=True, 
                max_length=512
            )
            
            if torch.cuda.is_available():
                encoded_text = {k: v.to('cuda') for k, v in encoded_text.items()}
            
            with torch.no_grad():
                generated_tokens = self.model.generate(
                    **encoded_text,
                    max_length=512,
                    num_beams=5,
                    early_stopping=True
                )
            
            translation = self.tokenizer.batch_decode(
                generated_tokens, 
                skip_special_tokens=True
            )
            
            translated_text = translation[0] if translation else ""
            
            self.root.after(0, self.display_translation, translated_text)
            
        except Exception as e:
            error_msg = f"翻译失败: {str(e)}"
            self.root.after(0, lambda msg=error_msg: messagebox.showerror("错误", msg))
    
    def display_translation(self, translation):
        """显示翻译结果"""
        if translation:
            self.switch_to_text_mode()
            
            display_content = f"【原文】\n{self.extracted_text}\n\n【中文翻译】\n{translation}"
            
            self.text_display.delete(1.0, tk.END)
            self.text_display.insert(1.0, display_content)
            
            self.translated_text = translation
            self.watermark_label.config(text="翻译完成 - 右键复制")
            
            # 翻译完成后也保持高透明度，方便对照原文
            self.root.attributes('-alpha', 0.85)  # 设置为85%透明度
        else:
            messagebox.showinfo("提示", "翻译失败")
    
    def switch_to_text_mode(self):
        """切换到文本显示模式"""
        self.text_mode = True
        self.watermark_label.pack_forget()
        self.text_frame.pack(expand=True, fill='both')
        self.root.attributes('-alpha', self.opacity)
    
    def copy_text(self):
        """复制文本"""
        try:
            if self.text_mode:
                selected_text = self.text_display.get(tk.SEL_FIRST, tk.SEL_LAST)
                if selected_text:
                    pyperclip.copy(selected_text)
                else:
                    all_text = self.text_display.get(1.0, tk.END).strip()
                    if all_text:
                        pyperclip.copy(all_text)
            elif self.extracted_text:
                pyperclip.copy(self.extracted_text)
        except:
            pass
    
    def clear_text(self):
        """清除文本"""
        if self.text_mode:
            self.text_display.delete(1.0, tk.END)
            self.extracted_text = ""
            self.translated_text = ""
            self.watermark_label.config(text="右键提取文字并翻译")
            
            # 清除文本时恢复原始透明度
            self.opacity = 0.3
            self.root.attributes('-alpha', self.opacity)
    
    def show_context_menu(self, event):
        """显示右键菜单"""
        # 更新翻译菜单项状态
        if TRANSLATION_AVAILABLE and self.extracted_text and self.translation_enabled:
            self.context_menu.entryconfig("翻译为中文", state='normal')
        elif TRANSLATION_AVAILABLE:
            self.context_menu.entryconfig("翻译为中文", state='disabled')
        
        # 更新缩放菜单项状态
        if self.resize_mode:
            self.context_menu.entryconfig("缩放", state='disabled')
            self.context_menu.entryconfig("完成缩放", state='normal')
        else:
            self.context_menu.entryconfig("缩放", state='normal')
            self.context_menu.entryconfig("完成缩放", state='disabled')
        
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()
    
    def on_label_click(self, event):
        self.start_window_drag(event)
    
    def on_left_click(self, event):
        pass
    
    def on_text_click(self, event):
        """文本区域点击事件 - 检查是否有选中文字"""
        try:
            # 检查是否有选中的文字
            selected_text = self.text_display.get(tk.SEL_FIRST, tk.SEL_LAST)
            # 如果有选中的文字，不启动拖动
            if selected_text and selected_text.strip():
                pass
            else:
                # 没有选中文字，允许拖动
                self.start_window_drag(event)
        except tk.TclError:
            # 没有选中的文字时会有TclError，允许拖动
            self.start_window_drag(event)
    
    def on_text_drag(self, event):
        """文本区域拖动事件 - 只有在没有选中文字时才拖动"""
        try:
            # 检查是否有选中的文字
            selected_text = self.text_display.get(tk.SEL_FIRST, tk.SEL_LAST)
            # 如果有选中的文字，不拖动
            if selected_text and selected_text.strip():
                pass
            else:
                # 没有选中文字，允许拖动
                x = event.x_root - self.drag_start_x
                y = event.y_root - self.drag_start_y
                current_x = self.root.winfo_x()
                current_y = self.root.winfo_y()
                self.root.geometry(f"+{current_x + x}+{current_y + y}")
                self.drag_start_x = event.x_root
                self.drag_start_y = event.y_root
        except tk.TclError:
            # 没有选中的文字时会有TclError，允许拖动
            x = event.x_root - self.drag_start_x
            y = event.y_root - self.drag_start_y
            current_x = self.root.winfo_x()
            current_y = self.root.winfo_y()
            self.root.geometry(f"+{current_x + x}+{current_y + y}")
            self.drag_start_x = event.x_root
            self.drag_start_y = event.y_root
    
    def start_window_drag(self, event):
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
    
    def on_drag(self, event):
        x = event.x_root - self.drag_start_x
        y = event.y_root - self.drag_start_y
        current_x = self.root.winfo_x()
        current_y = self.root.winfo_y()
        self.root.geometry(f"+{current_x + x}+{current_y + y}")
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
    
    def stop_drag(self, event):
        pass
    

    
    def toggle_resize_mode(self):
        """切换缩放模式"""
        self.resize_mode = not self.resize_mode
        if self.resize_mode:
            self.enter_resize_mode()
        else:
            self.exit_resize_mode()
            
    def enter_resize_mode(self):
        """进入缩放模式"""
        # 在画布上绘制调整边框
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.canvas.tk.call('raise', self.canvas._w)
        self.draw_resize_handles()
        
        # 绑定双击退出缩放模式
        self.canvas.bind('<Double-Button-1>', self.on_double_click_exit)
        
    def exit_resize_mode(self, event=None):
        """退出缩放模式"""
        if not self.resize_mode:
            return
            
        # 隐藏调整边框
        self.canvas.place_forget()
        self.resize_handle = None
        self.resize_mode = False
        
    def on_double_click_exit(self, event):
        """双击退出缩放模式"""
        self.exit_resize_mode()
        
    def draw_resize_handles(self):
        """绘制调整手柄和虚线边框"""
        self.canvas.delete('all')
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        
        # 绘制虚线边框
        self.canvas.create_rectangle(
            2, 2, width-2, height-2,
            outline='blue',
            width=2,
            dash=(5, 5),
            tags='border'
        )
        
        # 绘制8个调整手柄（小方块）
        handle_size = 8
        
        # 四个角
        handles = [
            (0, 0, 'nw'),  # 左上角
            (width, 0, 'ne'),  # 右上角
            (0, height, 'sw'),  # 左下角
            (width, height, 'se'),  # 右下角
        ]
        
        # 四边中点
        handles.extend([
            (width//2, 0, 'n'),  # 上边中点
            (width//2, height, 's'),  # 下边中点
            (0, height//2, 'w'),  # 左边中点
            (width, height//2, 'e'),  # 右边中点
        ])
        
        for x, y, direction in handles:
            self.canvas.create_rectangle(
                x - handle_size//2, y - handle_size//2,
                x + handle_size//2, y + handle_size//2,
                fill='blue',
                outline='white',
                width=1,
                tags=('handle', direction)
            )
    
    def get_resize_cursor(self, direction):
        """根据方向获取对应的光标"""
        cursors = {
            'nw': 'size_nw_se',
            'ne': 'size_ne_sw',
            'sw': 'size_ne_sw',
            'se': 'size_nw_se',
            'n': 'size_ns',
            's': 'size_ns',
            'w': 'size_we',
            'e': 'size_we'
        }
        return cursors.get(direction, 'arrow')
    
    def on_canvas_motion(self, event):
        """鼠标在画布上移动时改变光标"""
        if self.resize_mode:
            # 检查是否在调整手柄上
            item = self.canvas.find_closest(event.x, event.y)[0]
            tags = self.canvas.gettags(item)
            
            if 'handle' in tags:
                for direction in ['nw', 'ne', 'sw', 'se', 'n', 's', 'w', 'e']:
                    if direction in tags:
                        self.canvas.config(cursor=self.get_resize_cursor(direction))
                        break
            else:
                self.canvas.config(cursor='arrow')
    
    def on_canvas_click(self, event):
        """画布点击事件"""
        if self.resize_mode:
            item = self.canvas.find_closest(event.x, event.y)[0]
            tags = self.canvas.gettags(item)
            
            if 'handle' in tags:
                for direction in ['nw', 'ne', 'sw', 'se', 'n', 's', 'w', 'e']:
                    if direction in tags:
                        self.resize_handle = direction
                        self.start_x = event.x_root
                        self.start_y = event.y_root
                        self.start_width = self.root.winfo_width()
                        self.start_height = self.root.winfo_height()
                        self.start_window_x = self.root.winfo_x()
                        self.start_window_y = self.root.winfo_y()
                        break
    
    def on_canvas_drag(self, event):
        """画布拖动事件 - 调整窗口大小"""
        if self.resize_mode and self.resize_handle:
            dx = event.x_root - self.start_x
            dy = event.y_root - self.start_y
            
            new_width = self.start_width
            new_height = self.start_height
            new_x = self.start_window_x
            new_y = self.start_window_y
            
            if self.resize_handle == 'se':  # 右下角
                new_width = max(100, self.start_width + dx)
                new_height = max(50, self.start_height + dy)
            elif self.resize_handle == 'sw':  # 左下角
                new_width = max(100, self.start_width - dx)
                new_height = max(50, self.start_height + dy)
                new_x = self.start_window_x + dx if new_width > 100 else self.start_window_x + self.start_width - 100
            elif self.resize_handle == 'ne':  # 右上角
                new_width = max(100, self.start_width + dx)
                new_height = max(50, self.start_height - dy)
                new_y = self.start_window_y + dy if new_height > 50 else self.start_window_y + self.start_height - 50
            elif self.resize_handle == 'nw':  # 左上角
                new_width = max(100, self.start_width - dx)
                new_height = max(50, self.start_height - dy)
                new_x = self.start_window_x + dx if new_width > 100 else self.start_window_x + self.start_width - 100
                new_y = self.start_window_y + dy if new_height > 50 else self.start_window_y + self.start_height - 50
            elif self.resize_handle == 'n':  # 上边
                new_height = max(50, self.start_height - dy)
                new_y = self.start_window_y + dy if new_height > 50 else self.start_window_y + self.start_height - 50
            elif self.resize_handle == 's':  # 下边
                new_height = max(50, self.start_height + dy)
            elif self.resize_handle == 'w':  # 左边
                new_width = max(100, self.start_width - dx)
                new_x = self.start_window_x + dx if new_width > 100 else self.start_window_x + self.start_width - 100
            elif self.resize_handle == 'e':  # 右边
                new_width = max(100, self.start_width + dx)
            
            self.root.geometry(f"{int(new_width)}x{int(new_height)}+{int(new_x)}+{int(new_y)}")
            
            # 更新窗口大小变量
            self.window_width = int(new_width)
            self.window_height = int(new_height)
            
            # 重绘调整手柄
            self.draw_resize_handles()
    
    def on_canvas_release(self, event):
        """释放鼠标"""
        self.resize_handle = None
    
    def show_opacity_slider(self):
        """显示透明度调节滑块"""
        # 创建透明度调节窗口
        opacity_window = tk.Toplevel(self.root)
        opacity_window.title("透明度调节")
        opacity_window.geometry("300x120")
        opacity_window.resizable(False, False)
        
        # 设置窗口位置在主窗口旁边
        main_x = self.root.winfo_x()
        main_y = self.root.winfo_y()
        main_width = self.root.winfo_width()
        opacity_window.geometry(f"+{main_x + main_width + 10}+{main_y}")
        
        # 窗口始终置顶
        opacity_window.attributes('-topmost', True)
        
        # 创建滑块
        slider_frame = tk.Frame(opacity_window, bg='white')
        slider_frame.pack(pady=20, padx=20, fill='both', expand=True)
        
        # 当前透明度显示
        opacity_label = tk.Label(
            slider_frame, 
            text=f"当前透明度: {int(self.opacity * 100)}%",
            font=('Microsoft YaHei', 10),
            bg='white'
        )
        opacity_label.pack(pady=(0, 10))
        
        # 滑块
        opacity_slider = tk.Scale(
            slider_frame,
            from_=10,  # 最低10%
            to=90,    # 最高90%
            orient=tk.HORIZONTAL,
            length=250,
            bg='white',
            highlightthickness=0,
            command=self.update_opacity_from_slider
        )
        opacity_slider.set(self.opacity * 100)  # 设置当前值
        opacity_slider.pack()
        
        # 绑定滑块值变化事件
        def on_slider_change(value):
            # 实时更新透明度
            self.opacity = float(value) / 100
            self.root.attributes('-alpha', self.opacity)
            opacity_label.config(text=f"当前透明度: {int(float(value))}%")
        
        opacity_slider.config(command=on_slider_change)
        
        # 预设透明度按钮
        button_frame = tk.Frame(opacity_window, bg='white')
        button_frame.pack(pady=(0, 10))
        
        # 水印模式按钮（30%）
        watermark_btn = tk.Button(
            button_frame,
            text="水印模式 (30%)",
            command=lambda: self.set_opacity_preset(0.3, opacity_slider, opacity_label),
            font=('Microsoft YaHei', 9),
            width=12
        )
        watermark_btn.pack(side='left', padx=5)
        
        # 阅读模式按钮（85%）
        reading_btn = tk.Button(
            button_frame,
            text="阅读模式 (85%)",
            command=lambda: self.set_opacity_preset(0.85, opacity_slider, opacity_label),
            font=('Microsoft YaHei', 9),
            width=12
        )
        reading_btn.pack(side='left', padx=5)
        
        # 关闭窗口处理
        def on_closing():
            opacity_window.destroy()
        
        opacity_window.protocol("WM_DELETE_WINDOW", on_closing)
        
        # 窗口失去焦点时自动关闭
        def lose_focus(event):
            opacity_window.destroy()
        
        opacity_window.bind('<FocusOut>', lose_focus)
        
        # 1秒后自动关闭（如果用户不操作）
        opacity_window.after(3000, on_closing)
    
    def update_opacity_from_slider(self, value):
        """从滑块更新透明度"""
        self.opacity = float(value) / 100
        self.root.attributes('-alpha', self.opacity)
    
    def set_opacity_preset(self, preset_opacity, slider, label):
        """设置预设透明度"""
        self.opacity = preset_opacity
        self.root.attributes('-alpha', self.opacity)
        slider.set(preset_opacity * 100)
        label.config(text=f"当前透明度: {int(preset_opacity * 100)}%")
    
    def close_app(self):
        self.root.quit()
        self.root.destroy()
    
    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = WatermarkWithTranslation()
    app.run()