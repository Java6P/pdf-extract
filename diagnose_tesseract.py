import os
import sys
import pytesseract
from PIL import Image
import fitz
import tempfile

print("="*60)
print("Tesseract OCR 诊断工具")
print("="*60)

TESSERACT_PATHS = [
    r"D:\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]

found_path = None
for path in TESSERACT_PATHS:
    if os.path.exists(path):
        print(f"\n[OK] 找到 Tesseract: {path}")
        found_path = path
        break
    else:
        print(f"[--] 路径不存在: {path}")

if not found_path:
    print("\n[错误] 未找到 Tesseract OCR 可执行文件")
    print(f"请确认安装路径是否正确: D:\\Tesseract-OCR")
    sys.exit(1)

print(f"\n设置 Tesseract 路径为: {found_path}")
pytesseract.pytesseract.tesseract_cmd = found_path

try:
    print("\n" + "-"*60)
    print("检查 Tesseract 版本...")
    version = pytesseract.get_tesseract_version()
    print(f"[OK] Tesseract 版本: {version}")
except Exception as e:
    print(f"[错误] 无法获取 Tesseract 版本: {e}")
    sys.exit(1)

try:
    print("\n" + "-"*60)
    print("检查可用语言包...")
    langs = pytesseract.get_languages()
    print(f"[OK] 可用语言包: {langs}")
    
    if 'chi_sim' in langs:
        print("[OK] 简体中文语言包 (chi_sim) 已安装")
    else:
        print("[警告] 未找到简体中文语言包 (chi_sim)")
        print("\n请按以下步骤安装中文语言包:")
        print("1. 访问 https://github.com/tesseract-ocr/tessdata")
        print("2. 下载 chi_sim.traineddata 文件")
        print(f"3. 将文件复制到: {os.path.dirname(found_path)}\\tessdata\\")
        
        tessdata_dir = os.path.join(os.path.dirname(found_path), 'tessdata')
        if os.path.exists(tessdata_dir):
            print(f"\n当前 tessdata 目录内容: {tessdata_dir}")
            for f in os.listdir(tessdata_dir):
                if f.endswith('.traineddata'):
                    print(f"  - {f}")
except Exception as e:
    print(f"[错误] 无法获取语言包列表: {e}")

print("\n" + "="*60)
print("尝试简单 OCR 测试...")
print("="*60)

test_text = "申报宿舍: 10#A220"
print(f"\n测试文本: {test_text}")

try:
    folder_path = r"C:\Users\afany\Desktop\研究生第六党支部\示范宿舍"
    pdf_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.pdf')]
    
    if pdf_files:
        test_pdf = os.path.join(folder_path, pdf_files[0])
        print(f"\n使用 PDF 进行测试: {pdf_files[0]}")
        
        doc = fitz.open(test_pdf)
        page = doc[0]
        
        text_layer = page.get_text()
        if text_layer.strip():
            print("\n[信息] PDF 包含文本层:")
            print("-"*40)
            lines = text_layer.strip().split('\n')[:20]
            for i, line in enumerate(lines):
                if line.strip():
                    print(f"  {i+1}: {line.strip()}")
            
            import re
            patterns = [
                r'申报宿舍[:：\s]*([0-9]+#[A-Za-z]?[0-9]+)',
                r'宿舍号?[:：\s]*([0-9]+#[A-Za-z]?[0-9]+)',
                r'([0-9]+#[A-Za-z][0-9]+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, text_layer)
                if match:
                    print(f"\n[OK] 从文本层匹配到宿舍号: {match.group(1)}")
                    break
        else:
            print("\n[信息] PDF 不包含文本层，这是扫描版 PDF")
            
            print("\n尝试将 PDF 转换为图片并进行 OCR...")
            mat = fitz.Matrix(2.0, 2.0)
            pix = page.get_pixmap(matrix=mat)
            
            temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            pix.save(temp_path)
            doc.close()
            
            print(f"临时图片已保存: {temp_path}")
            
            try:
                img = Image.open(temp_path)
                print("\n正在进行 OCR 识别 (chi_sim+eng)...")
                ocr_result = pytesseract.image_to_string(img, lang='chi_sim+eng')
                
                if ocr_result.strip():
                    print("\nOCR 识别结果:")
                    print("-"*40)
                    lines = ocr_result.strip().split('\n')[:30]
                    for i, line in enumerate(lines):
                        if line.strip():
                            print(f"  {i+1}: {line.strip()}")
                    
                    for pattern in patterns:
                        match = re.search(pattern, ocr_result)
                        if match:
                            print(f"\n[OK] 从 OCR 结果匹配到宿舍号: {match.group(1)}")
                            break
                else:
                    print("\n[警告] OCR 未识别到任何文本")
                    
            except Exception as e:
                print(f"[错误] OCR 识别失败: {e}")
                import traceback
                traceback.print_exc()
            finally:
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                    print(f"\n临时图片已删除")
    else:
        print("\n[警告] 未找到 PDF 文件进行测试")
        
except Exception as e:
    print(f"[错误] 测试过程中出错: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("诊断完成")
print("="*60)
