import sys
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
import os
import torch

# 添加small100目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'small100'))

try:
    from transformers import M2M100ForConditionalGeneration
    from small100.tokenization_small100 import SMALL100Tokenizer
except ImportError:
    print("警告: 翻译模块导入失败，翻译功能将不可用")
    M2M100ForConditionalGeneration = None
    SMALL100Tokenizer = None

class TextExtractionWatermarkApp:
    def __init__(self):
        self.root = tk.Tk()
        self.setup_window()
        self.create_widgets()
        self.setup_drag()
        
        # 文本提取相关变量
        self.extracted_text = ""
        self.is_extracting = False
        
        # 翻译相关变量
        self.translator = None
        self.translated_text = ""
        self.translation_mode = False
        
        # 检查并设置Tesseract路径
        self.setup_tesseract()
        
        # 初始化翻译器
        self.setup_translator()
        
    def setup_window(self):
        # 设置窗口属性
        self.root.title("文字提取水印")
        self.root.overrideredirect(True)  # 移除窗口边框和标题栏
        self.root.attributes('-topmost', True)  # 始终置顶
        self.root.attributes('-alpha', 0.3)  # 设置透明度
        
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
        
    def create_widgets(self):
        # 创建主框架
        self.main_frame = tk.Frame(self.root, bg='white')
        self.main_frame.pack(fill='both', expand=True)
        
        # 创建灰色水印蒙版
        self.watermark_label = tk.Label(
            self.main_frame,
            text="右键选择'提取文字'",
            bg='gray70',
            relief='flat',
            font=('Arial', 12)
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
            font=('Microsoft YaHei', 11, 'bold'),  # 使用微软雅黑字体加粗
            fg='black',  # 黑色文字
            bg='gray70',  # 灰色背景，与水印一致
            relief='flat',
            bd=0,  # 无边框
            highlightthickness=0,  # 无高亮边框
            selectbackground='#404040',  # 选中背景（深灰色）
            selectforeground='white',  # 选中文字颜色（白色）
            insertbackground='black',  # 光标颜色
            exportselection=True  # 允许导出选中内容
        )
        self.text_display.pack(expand=True, fill='both', padx=5, pady=5)
        
        # 配置滚动条样式
        try:
            # 尝试设置滚动条颜色
            self.text_display.vbar.config(
                bg='gray60',
                troughcolor='gray70',
                activebackground='gray50',
                borderwidth=0
            )
        except:
            # 如果设置失败，使用默认样式
            pass
        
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
        self.root.bind('<Escape>', self.exit_resize_mode)  # ESC键退出缩放
        self.root.bind('<Return>', self.exit_resize_mode)  # Enter键退出缩放
        self.root.bind('<Control-c>', self.copy_text)  # Ctrl+C 复制文本
        self.root.bind('<Control-v>', self.paste_text)  # Ctrl+V 粘贴文本
        
        # 创建右键菜单
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="提取文字", command=self.extract_text_from_area)
        
        # 翻译菜单（如果翻译器可用）
        self.translate_menu_item = self.context_menu.add_command(label="翻译为中文", command=self.translate_to_chinese)
        
        self.context_menu.add_separator()
        self.context_menu.add_command(label="复制文本", command=self.copy_text)
        self.context_menu.add_command(label="粘贴文本", command=self.paste_text)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="清除文本", command=self.clear_text)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="关闭", command=self.close_app)
        self.context_menu.add_separator()
        self.resize_menu_item = self.context_menu.add_command(label="缩放", command=self.toggle_resize_mode)
        self.context_menu.add_command(label="完成缩放", command=self.exit_resize_mode)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="增加透明度", command=self.increase_opacity)
        self.context_menu.add_command(label="减少透明度", command=self.decrease_opacity)
        
        self.opacity = 0.3
        self.text_mode = False  # 文本模式标志
        
    def setup_drag(self):
        # 设置拖动功能
        self.drag_start_x = 0
        self.drag_start_y = 0
        
        self.watermark_label.bind('<Button-1>', self.on_label_click)
        self.watermark_label.bind('<B1-Motion>', self.on_drag)
        self.watermark_label.bind('<ButtonRelease-1>', self.stop_drag)
        
        # 绑定文本显示区域事件
        self.text_display.bind('<Button-1>', self.on_text_click)
        self.text_display.bind('<B1-Motion>', self.on_text_drag)
        self.text_display.bind('<ButtonRelease-1>', self.stop_drag)
        
        # 绑定画布事件
        self.canvas.bind('<Motion>', self.on_canvas_motion)
        self.canvas.bind('<Button-1>', self.on_canvas_click)
        self.canvas.bind('<B1-Motion>', self.on_canvas_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_canvas_release)
        
    def on_label_click(self, event):
        if not self.resize_mode and not self.text_mode:
            self.start_window_drag(event)
            
    def on_text_click(self, event):
        if not self.resize_mode and self.text_mode:
            self.start_window_drag(event)
            
    def on_text_drag(self, event):
        if not self.resize_mode and self.text_mode:
            x = event.x_root - self.drag_start_x
            y = event.y_root - self.drag_start_y
            current_x = self.root.winfo_x()
            current_y = self.root.winfo_y()
            self.root.geometry(f"+{current_x + x}+{current_y + y}")
            self.drag_start_x = event.x_root
            self.drag_start_y = event.y_root
        
    def on_left_click(self, event):
        # 左键点击不做任何操作（除了拖动）
        pass
        
    def start_window_drag(self, event):
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        
    def on_drag(self, event):
        if not self.resize_mode and not self.text_mode:
            x = event.x_root - self.drag_start_x
            y = event.y_root - self.drag_start_y
            current_x = self.root.winfo_x()
            current_y = self.root.winfo_y()
            self.root.geometry(f"+{current_x + x}+{current_y + y}")
            self.drag_start_x = event.x_root
            self.drag_start_y = event.y_root
        
    def stop_drag(self, event):
        pass
        
    def extract_text_from_area(self):
        """提取水印覆盖区域的文字"""
        if self.is_extracting:
            return
            
        # 获取窗口位置和大小
        window_x = self.root.winfo_x()
        window_y = self.root.winfo_y()
        window_width = self.root.winfo_width()
        window_height = self.root.winfo_height()
        
        # 隐藏窗口以便截图
        self.root.withdraw()
        time.sleep(0.2)  # 等待窗口完全隐藏
        
        try:
            # 截取指定区域
            screenshot = ImageGrab.grab(bbox=(window_x, window_y, window_x + window_width, window_y + window_height))
            
            # 在新线程中进行OCR识别
            self.is_extracting = True
            threading.Thread(target=self.perform_ocr, args=(screenshot,), daemon=True).start()
            
        except Exception as e:
            messagebox.showerror("错误", f"截图失败: {str(e)}")
            self.root.deiconify()
            self.is_extracting = False
            
    def setup_tesseract(self):
        """设置Tesseract路径"""
        # 直接使用用户指定的路径
        tesseract_path = r"F:\tool\ocr\tesseract.exe"
        
        # 检查路径是否存在
        if os.path.exists(tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
            print(f"使用Tesseract: {tesseract_path}")
            
            # 测试是否能正常工作
            try:
                version = pytesseract.get_tesseract_version()
                print(f"Tesseract版本: {version}")
            except Exception as e:
                print(f"Tesseract测试失败: {e}")
                messagebox.showerror("错误", f"Tesseract路径配置正确但无法启动:\n{tesseract_path}\n\n错误信息: {str(e)}")
        else:
            print(f"错误: Tesseract路径不存在: {tesseract_path}")
            messagebox.showerror("错误", f"Tesseract文件不存在:\n{tesseract_path}\n\n请检查路径是否正确")
    
    def setup_translator(self):
        """设置翻译器"""
        if M2M100ForConditionalGeneration is None:
            print("翻译模块不可用，翻译功能将被禁用")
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
            
            self.translator = True
            print("翻译模型初始化完成")
            
        except Exception as e:
            print(f"翻译模型加载失败: {e}")
            self.translator = False
    
    def perform_ocr(self, image):
        """执行OCR识别"""
        try:
            # 预处理图像以提高OCR准确率
            # 转换为灰度图
            if image.mode != 'L':
                image = image.convert('L')
            
            # 尝试多种语言配置
            text = ""
            try:
                # 首先尝试中英文识别
                text = pytesseract.image_to_string(image, lang='chi_sim+eng')
            except:
                try:
                    # 如果失败，尝试仅中文
                    text = pytesseract.image_to_string(image, lang='chi_sim')
                except:
                    try:
                        # 最后尝试仅英文
                        text = pytesseract.image_to_string(image, lang='eng')
                    except Exception as e:
                        raise Exception(f"OCR语言配置失败: {str(e)}")
            
            # 在主线程中更新UI
            self.root.after(0, self.update_text_display, text.strip())
            
        except Exception as e:
            error_msg = f"OCR识别失败: {str(e)}"
            # 提供更详细的错误信息
            if "TesseractNotFound" in str(e):
                error_msg = "未找到Tesseract OCR引擎\n\n解决方法:\n1. 下载Tesseract: https://github.com/UB-Mannheim/tesseract/wiki\n2. 安装时勾选中文语言包\n3. 重新运行程序"
            elif "is not installed" in str(e):
                error_msg = f"Tesseract语言包未安装\n\n缺少: {str(e)}\n请重新安装Tesseract并勾选中文语言包"
            
            self.root.after(0, lambda msg=error_msg: messagebox.showerror("错误", msg))
        finally:
            self.is_extracting = False
            self.root.after(0, self.root.deiconify)
            
    def update_text_display(self, text):
        """更新文本显示"""
        self.extracted_text = text
        
        if text:
            # 切换到文本模式
            self.switch_to_text_mode()
            self.text_display.delete(1.0, tk.END)
            self.text_display.insert(1.0, text)
            
            # 配置文本标签以提高可读性
            self.text_display.tag_config('all', font=('Microsoft YaHei', 11, 'bold'))
            
            self.watermark_label.config(text=f"已提取 {len(text)} 个字符 - 右键复制")
        else:
            messagebox.showinfo("提示", "未识别到文字")
    
    def translate_to_chinese(self):
        """翻译当前文本为中文"""
        if not self.extracted_text:
            messagebox.showinfo("提示", "请先提取文字")
            return
        
        if not self.translator:
            messagebox.showerror("错误", "翻译模块不可用，请检查翻译模型")
            return
        
        # 在新线程中进行翻译
        threading.Thread(target=self.perform_translation, args=(self.extracted_text,), daemon=True).start()
    
    def perform_translation(self, text):
        """执行翻译"""
        try:
            print("正在翻译...")
            
            # 编码输入文本
            encoded_text = self.tokenizer(
                text, 
                return_tensors="pt", 
                padding=True, 
                truncation=True, 
                max_length=512
            )
            
            # 如果使用GPU，将输入也移到GPU
            if torch.cuda.is_available():
                encoded_text = {k: v.to('cuda') for k, v in encoded_text.items()}
            
            # 生成翻译
            with torch.no_grad():
                generated_tokens = self.model.generate(
                    **encoded_text,
                    max_length=512,
                    num_beams=5,
                    early_stopping=True
                )
            
            # 解码结果
            translation = self.tokenizer.batch_decode(
                generated_tokens, 
                skip_special_tokens=True
            )
            
            translated_text = translation[0] if translation else ""
            
            # 在主线程中更新UI显示翻译结果
            self.root.after(0, self.display_translation, translated_text)
            
        except Exception as e:
            error_msg = f"翻译失败: {str(e)}"
            self.root.after(0, lambda msg=error_msg: messagebox.showerror("错误", msg))
    
    def display_translation(self, translation):
        """显示翻译结果"""
        if translation:
            # 切换到文本模式
            self.switch_to_text_mode()
            
            # 构建显示内容：原文 + 翻译
            display_content = f"【原文】\n{self.extracted_text}\n\n【中文翻译】\n{translation}"
            
            self.text_display.delete(1.0, tk.END)
            self.text_display.insert(1.0, display_content)
            
            # 保存翻译结果
            self.translated_text = translation
            
            # 配置文本样式
            self.text_display.tag_config('original', font=('Microsoft YaHei', 10, 'normal'), foreground='#333333')
            self.text_display.tag_config('translated', font=('Microsoft YaHei', 11, 'bold'), foreground='black')
            
            # 应用样式标签
            original_start = "【原文】\n".__len__()
            original_end = original_start + len(self.extracted_text)
            translated_start = original_end + "\n\n【中文翻译】\n".__len__()
            translated_end = translated_start + len(translation)
            
            self.text_display.tag_add('original', f'1.{original_start}', f'1.{original_end}')
            self.text_display.tag_add('translated', f'1.{translated_start}', f'1.{translated_end}')
            
            self.watermark_label.config(text=f"已翻译 - 右键复制")
        else:
            messagebox.showinfo("提示", "翻译失败")
            
    def switch_to_text_mode(self):
        """切换到文本显示模式"""
        self.text_mode = True
        self.watermark_label.pack_forget()
        self.text_frame.pack(expand=True, fill='both')
        
        # 保持原有的透明度，使用灰色背景
        self.root.attributes('-alpha', self.opacity)
        
    def switch_to_watermark_mode(self):
        """切换到水印模式"""
        self.text_mode = False
        self.text_frame.pack_forget()
        self.watermark_label.pack(expand=True, fill='both')
        
        # 恢复原始透明度
        self.root.attributes('-alpha', self.opacity)
        
    def copy_text(self):
        """复制文本到剪贴板"""
        if self.text_mode:
            try:
                selected_text = self.text_display.get(tk.SEL_FIRST, tk.SEL_LAST)
                if selected_text:
                    pyperclip.copy(selected_text)
                    messagebox.showinfo("提示", "已复制选中文本")
                else:
                    # 如果没有选中文本，复制全部
                    all_text = self.text_display.get(1.0, tk.END).strip()
                    if all_text:
                        pyperclip.copy(all_text)
                        messagebox.showinfo("提示", "已复制全部文本")
            except:
                pass
        elif self.extracted_text:
            try:
                pyperclip.copy(self.extracted_text)
                messagebox.showinfo("提示", "已复制提取的文本")
            except:
                pass
                
    def paste_text(self):
        """从剪贴板粘贴文本"""
        try:
            clipboard_text = pyperclip.paste()
            if clipboard_text:
                if not self.text_mode:
                    self.switch_to_text_mode()
                self.text_display.insert(tk.INSERT, clipboard_text)
        except:
            pass
            
    def clear_text(self):
        """清除文本"""
        if self.text_mode:
            self.text_display.delete(1.0, tk.END)
            self.extracted_text = ""
            self.watermark_label.config(text="右键选择'提取文字'")
            
    def show_context_menu(self, event):
        # 更新菜单项显示
        if self.resize_mode:
            self.context_menu.entryconfig("缩放", state='disabled')
            self.context_menu.entryconfig("完成缩放", state='normal')
        else:
            self.context_menu.entryconfig("缩放", state='normal')
            self.context_menu.entryconfig("完成缩放", state='disabled')
        
        # 更新翻译菜单项状态
        if self.translator and self.extracted_text:
            self.context_menu.entryconfig("翻译为中文", state='normal')
        else:
            self.context_menu.entryconfig("翻译为中文", state='disabled')
            
        # 显示右键菜单
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()
            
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
        
    def increase_opacity(self):
        if self.opacity < 0.8:
            self.opacity += 0.1
            self.root.attributes('-alpha', self.opacity)
            
    def decrease_opacity(self):
        if self.opacity > 0.1:
            self.opacity -= 0.1
            self.root.attributes('-alpha', self.opacity)
            
    def close_app(self):
        self.root.quit()
        self.root.destroy()
        
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = TextExtractionWatermarkApp()
    app.run()