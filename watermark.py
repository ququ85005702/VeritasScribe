import sys
import tkinter as tk
from tkinter import ttk
import win32gui
import win32con
import win32api

class WatermarkApp:
    def __init__(self):
        self.root = tk.Tk()
        self.setup_window()
        self.create_widgets()
        self.setup_drag()
        
    def setup_window(self):
        # 设置窗口属性
        self.root.title("水印")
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
            text="",
            bg='gray70',
            relief='flat'
        )
        self.watermark_label.pack(expand=True, fill='both')
        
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
        
        # 创建右键菜单
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="关闭", command=self.close_app)
        self.context_menu.add_separator()
        self.resize_menu_item = self.context_menu.add_command(label="缩放", command=self.toggle_resize_mode)
        self.context_menu.add_command(label="完成缩放", command=self.exit_resize_mode)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="增加透明度", command=self.increase_opacity)
        self.context_menu.add_command(label="减少透明度", command=self.decrease_opacity)
        
        self.opacity = 0.3
        
    def setup_drag(self):
        # 设置拖动功能
        self.drag_start_x = 0
        self.drag_start_y = 0
        
        self.watermark_label.bind('<Button-1>', self.on_label_click)
        self.watermark_label.bind('<B1-Motion>', self.on_drag)
        self.watermark_label.bind('<ButtonRelease-1>', self.stop_drag)
        
        # 绑定画布事件
        self.canvas.bind('<Motion>', self.on_canvas_motion)
        self.canvas.bind('<Button-1>', self.on_canvas_click)
        self.canvas.bind('<B1-Motion>', self.on_canvas_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_canvas_release)
        
    def on_label_click(self, event):
        if not self.resize_mode:
            self.start_window_drag(event)
            
    def on_left_click(self, event):
        # 左键点击不做任何操作（除了拖动）
        pass
        
    def start_window_drag(self, event):
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        
    def on_drag(self, event):
        if not self.resize_mode:
            x = event.x_root - self.drag_start_x
            y = event.y_root - self.drag_start_y
            current_x = self.root.winfo_x()
            current_y = self.root.winfo_y()
            self.root.geometry(f"+{current_x + x}+{current_y + y}")
            self.drag_start_x = event.x_root
            self.drag_start_y = event.y_root
        
    def stop_drag(self, event):
        pass
        
    def show_context_menu(self, event):
        # 更新菜单项显示
        if self.resize_mode:
            self.context_menu.entryconfig("缩放", state='disabled')
            self.context_menu.entryconfig("完成缩放", state='normal')
        else:
            self.context_menu.entryconfig("缩放", state='normal')
            self.context_menu.entryconfig("完成缩放", state='disabled')
            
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
        # 在画布上绘制调整边框（灰色蒙版已经存在）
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
    app = WatermarkApp()
    app.run()