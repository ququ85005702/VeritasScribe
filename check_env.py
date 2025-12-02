#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VeritasScribe 环境检查工具
检查所有依赖库和组件是否正确安装和配置
"""

import sys
import os
import subprocess
import importlib
from pathlib import Path

# 添加small100目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'small100'))

class EnvironmentChecker:
    def __init__(self):
        self.results = []
        self.all_passed = True
    
    def check_python_version(self):
        """检查Python版本"""
        version = sys.version_info
        if version.major >= 3 and version.minor >= 6:
            self.add_result("✅", "Python版本", f"Python {version.major}.{version.minor}.{version.micro}")
        else:
            self.add_result("❌", "Python版本", f"需要Python 3.6+，当前: {version.major}.{version.minor}.{version.micro}")
            self.all_passed = False
    
    def check_package(self, package_name, import_name=None, min_version=None):
        """检查Python包是否安装"""
        if import_name is None:
            import_name = package_name
        
        try:
            if import_name == "win32gui":
                import win32gui
                version = getattr(win32gui, '__version__', 'unknown')
                self.add_result("✅", package_name, f"已安装 (版本: {version})")
            elif import_name == "PIL":
                from PIL import Image, ImageGrab
                pil_version = Image.__version__
                self.add_result("✅", package_name, f"已安装 (版本: {pil_version})")
            else:
                module = importlib.import_module(import_name)
                version = getattr(module, '__version__', 'unknown')
                self.add_result("✅", package_name, f"已安装 (版本: {version})")
        except ImportError:
            self.add_result("❌", package_name, "未安装")
            self.all_passed = False
    
    def check_tesseract(self):
        """检查Tesseract OCR"""
        tesseract_path = r"F:\tool\ocr\tesseract.exe"
        
        if os.path.exists(tesseract_path):
            try:
                import pytesseract
                pytesseract.pytesseract.tesseract_cmd = tesseract_path
                version = pytesseract.get_tesseract_version()
                self.add_result("✅", "Tesseract OCR", f"已配置 (版本: {version})")
            except Exception as e:
                self.add_result("❌", "Tesseract OCR", f"配置失败: {str(e)}")
                self.all_passed = False
        else:
            self.add_result("❌", "Tesseract OCR", f"路径不存在: {tesseract_path}")
            self.all_passed = False
        
        # 检查语言包
        try:
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
            languages = pytesseract.get_languages(config='')
            if 'chi_sim' in languages:
                self.add_result("✅", "中文语言包", "已安装")
            else:
                self.add_result("❌", "中文语言包", "未安装，请重新安装Tesseract并勾选中文")
                self.all_passed = False
        except:
            pass
    
    def check_translation_model(self):
        """检查翻译模型"""
        model_path = Path("./small100")
        required_files = [
            "config.json",
            "pytorch_model.bin",
            "tokenization_small100.py",
            "sentencepiece.bpe.model",
            "tokenizer_config.json",
            "vocab.json"
        ]
        
        if not model_path.exists():
            self.add_result("⚠️", "翻译模型", "small100目录不存在（翻译功能将不可用）")
            return
        
        missing_files = []
        for file_name in required_files:
            if not (model_path / file_name).exists():
                missing_files.append(file_name)
        
        if not missing_files:
            try:
                from transformers import M2M100ForConditionalGeneration
                from small100.tokenization_small100 import SMALL100Tokenizer
                self.add_result("✅", "翻译模型", "Small100模型完整可用")
            except ImportError as e:
                self.add_result("⚠️", "翻译模型", f"模型文件存在但依赖缺失: {e}")
        else:
            self.add_result("❌", "翻译模型", f"缺少文件: {', '.join(missing_files)}")
    
    def check_gpu_support(self):
        """检查GPU支持"""
        try:
            import torch
            if torch.cuda.is_available():
                gpu_count = torch.cuda.device_count()
                gpu_name = torch.cuda.get_device_name(0) if gpu_count > 0 else "Unknown"
                self.add_result("✅", "GPU支持", f"CUDA可用 ({gpu_count}个设备: {gpu_name})")
            else:
                self.add_result("ℹ️", "GPU支持", "CUDA不可用，将使用CPU进行翻译")
        except ImportError:
            self.add_result("ℹ️", "GPU支持", "PyTorch未安装，跳过GPU检查")
    
    def add_result(self, status, component, details):
        """添加检查结果"""
        self.results.append({
            'status': status,
            'component': component,
            'details': details
        })
    
    def run_all_checks(self):
        """运行所有检查"""
        print("=" * 60)
        print("🔍 VeritasScribe 环境检查")
        print("=" * 60)
        print()
        
        # 基础检查
        self.check_python_version()
        self.check_package("Pillow", "PIL")
        self.check_package("pytesseract", "pytesseract")
        self.check_package("pyperclip", "pyperclip")
        self.check_package("pywin32", "win32gui")
        
        print()
        
        # Tesseract检查
        self.check_tesseract()
        
        print()
        
        # 翻译相关检查
        self.check_package("transformers", "transformers")
        self.check_package("torch", "torch")
        self.check_package("sentencepiece", "sentencepiece")
        self.check_translation_model()
        self.check_gpu_support()
    
    def print_results(self):
        """打印检查结果"""
        print()
        print("📋 检查结果汇总")
        print("-" * 60)
        
        for result in self.results:
            print(f"{result['status']} {result['component']:<20} {result['details']}")
        
        print()
        print("=" * 60)
        
        if self.all_passed:
            print("🎉 所有必需组件检查通过！VeritasScribe可以正常运行。")
            print()
            print("🚀 启动命令:")
            print("python main.py")
        else:
            print("⚠️ 发现问题，请根据上述提示解决后重新检查。")
            print()
            print("🔧 解决方案:")
            print("1. 安装缺失的Python包:")
            print("   pip install -r requirements.txt")
            print()
            print("2. 安装Tesseract OCR:")
            print("   https://github.com/UB-Mannheim/tesseract/wiki")
            print("   安装时请勾选Chinese Simplified语言包")
            print()
            print("3. 确保Tesseract路径正确:")
            print("   当前路径: F:\\tool\\ocr\\tesseract.exe")
        
        print("=" * 60)

def main():
    """主函数"""
    checker = EnvironmentChecker()
    checker.run_all_checks()
    checker.print_results()

if __name__ == "__main__":
    main()