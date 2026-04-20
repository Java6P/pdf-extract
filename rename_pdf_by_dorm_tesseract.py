import os
import re
import fitz
import tempfile
from PIL import Image
import pytesseract
import sys

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

TESSERACT_PATH = r"D:\Tesseract-OCR\tesseract.exe"

class DormPDFRenamer:
    def __init__(self, folder_path, zoom=2.0, debug=False, tesseract_path=None):
        self.folder_path = folder_path
        self.zoom = zoom
        self.debug = debug
        self.has_chinese_lang = False
        
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        elif os.path.exists(TESSERACT_PATH):
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
        
        self._check_tesseract()
        
    def _check_tesseract(self):
        try:
            langs = pytesseract.get_languages()
            if self.debug:
                print(f"[初始化] Tesseract 可用语言: {langs}")
            
            if 'chi_sim' in langs:
                self.has_chinese_lang = True
                print("[OK] 检测到中文语言包 (chi_sim)")
            else:
                print("[警告] 未检测到中文语言包 (chi_sim)")
                print("         将使用英文模式识别，可能影响中文识别")
                print("         但宿舍号格式（如10#A220）仍可识别")
                print("")
        except Exception as e:
            print(f"[错误] Tesseract OCR 未正确配置: {e}")
            print("")
            print("请确认 Tesseract 已正确安装:")
            print(f"  当前路径: {pytesseract.pytesseract.tesseract_cmd}")
            print("")
            raise
    
    def extract_text_from_pdf(self, pdf_path):
        try:
            doc = fitz.open(pdf_path)
            page = doc[0]
            text = page.get_text()
            doc.close()
            return text.strip() if text.strip() else None
        except Exception as e:
            if self.debug:
                print(f"    文本提取失败: {str(e)}")
            return None
    
    def pdf_page_to_image(self, pdf_path):
        doc = fitz.open(pdf_path)
        page = doc[0]
        
        mat = fitz.Matrix(self.zoom, self.zoom)
        pix = page.get_pixmap(matrix=mat)
        
        temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        pix.save(temp_path)
        doc.close()
        
        return temp_path
    
    def ocr_image(self, img_path):
        try:
            img = Image.open(img_path)
            
            if self.has_chinese_lang:
                if self.debug:
                    print("    使用中英文混合识别模式 (chi_sim+eng)")
                text = pytesseract.image_to_string(img, lang='chi_sim+eng')
            else:
                if self.debug:
                    print("    使用英文识别模式 (eng)")
                text = pytesseract.image_to_string(img, lang='eng')
            
            if self.debug and text.strip():
                print(f"    [调试] OCR识别到的文本:")
                lines = text.strip().split('\n')
                for i, line in enumerate(lines[:30]):
                    if line.strip():
                        safe_line = line.encode('ascii', errors='replace').decode('ascii')
                        print(f"      {i+1}: {safe_line}")
            
            return text
        except Exception as e:
            print(f"    OCR识别失败: {str(e)}")
            return None
    
    def extract_dorm_number_from_text(self, text):
        if not text:
            return None
        
        if self.debug:
            print(f"    [调试] 正在搜索宿舍号...")
        
        all_matches = []
        
        primary_patterns = [
            (r'申报宿舍[:：\s]*([0-9]+#[A-Za-z]?[0-9]+)', "申报宿舍+#格式"),
            (r'申报宿舍[:：\s]*([0-9]+[#号楼栋\-][A-Za-z]?[0-9]+)', "申报宿舍+分隔符"),
            (r'宿舍号?[:：\s]*([0-9]+#[A-Za-z]?[0-9]+)', "宿舍号+#格式"),
            (r'宿舍[:：\s]*([0-9]+[#号楼栋\-][A-Za-z]?[0-9]+)', "宿舍+分隔符"),
        ]
        
        for pattern, desc in primary_patterns:
            match = re.search(pattern, text)
            if match:
                if self.debug:
                    print(f"    [调试] 匹配到 '{desc}': {match.group(1)}")
                return match.group(1)
        
        secondary_patterns = [
            (r'([0-9]+#[A-Za-z][0-9]+)', "#格式 (如 10#A220)"),
            (r'([0-9]+[#\-][A-Za-z][0-9]+)', "#或-格式"),
            (r'([0-9]+号楼?[A-Za-z]?[0-9]+)', "号楼格式"),
            (r'(?<![0-9])([1-9][0-9]?[#\-][A-Za-z][0-9]{3,4})(?![0-9])', "宿舍号模式 (如10-A220)"),
        ]
        
        for pattern, desc in secondary_patterns:
            matches = re.findall(pattern, text)
            for m in matches:
                if m and len(m) >= 5:
                    if self.debug:
                        print(f"    [调试] 找到候选 '{desc}': {m}")
                    all_matches.append(m)
        
        if self.debug and all_matches:
            print(f"    [调试] 尝试OCR错误修正模式...")
        
        ocr_error_patterns = [
            (r'(?<![0-9])([1-9][0-9]?[A-Za-z]?[A-Za-z][0-9]{3,4})(?![0-9])', "OCR错误模式 (处理#被识别为N等)"),
        ]
        
        for pattern, desc in ocr_error_patterns:
            matches = re.findall(pattern, text)
            for m in matches:
                if m and len(m) >= 5:
                    corrected = self._correct_ocr_error(m)
                    if corrected:
                        if self.debug:
                            print(f"    [调试] 找到候选 '{desc}': {m} -> 修正为 {corrected}")
                        all_matches.append(corrected)
        
        if all_matches:
            filtered_matches = []
            for m in all_matches:
                if re.search(r'[#\-]', m):
                    filtered_matches.append(m)
            
            if filtered_matches:
                if self.debug:
                    print(f"    [调试] 选择第一个匹配: {filtered_matches[0]}")
                return filtered_matches[0]
            
            if self.debug:
                print(f"    [调试] 选择第一个候选: {all_matches[0]}")
            return all_matches[0]
        
        return None
    
    def _correct_ocr_error(self, text):
        if not text:
            return None
        
        match = re.match(r'^([1-9][0-9]?)([A-Za-z])([A-Za-z]?[0-9]{3,4})$', text)
        if match:
            building = match.group(1)
            char1 = match.group(2)
            rest = match.group(3)
            
            if char1 in ['N', 'H', 'K', 'X', 'M', 'W', 'U', 'V', 'I', 'L', 'O', 'S', 'T', 'Y', 'Z', 'Q']:
                return f"{building}#{rest}"
            
            if char1 in ['A', 'B', 'C', 'D', 'E', 'F']:
                if re.match(r'^[A-Za-z]', rest):
                    return f"{building}#{char1}{rest}"
                else:
                    return f"{building}#{char1}{rest}"
        
        match = re.match(r'^([1-9][0-9]?)([A-Za-z][0-9]{3,4})$', text)
        if match:
            building = match.group(1)
            room = match.group(2)
            return f"{building}#{room}"
        
        return None
    
    def format_dorm_name(self, dorm_str):
        if not dorm_str:
            return None
        
        dorm_str = dorm_str.strip()
        
        match = re.match(r'([0-9]+)[#号楼栋\-]([A-Za-z]?[0-9]+)', dorm_str)
        if match:
            building = match.group(1)
            room = match.group(2)
            return f"{building}-{room}"
        
        return dorm_str
    
    def process_single_pdf(self, pdf_path):
        try:
            filename = os.path.basename(pdf_path)
            print(f"  正在处理: {filename}")
            
            text_content = self.extract_text_from_pdf(pdf_path)
            
            if text_content:
                if self.debug:
                    print(f"    PDF包含文本层，尝试直接提取...")
                dorm_number = self.extract_dorm_number_from_text(text_content)
                
                if dorm_number:
                    formatted_name = self.format_dorm_name(dorm_number)
                    print(f"  从文本层识别到宿舍号: {dorm_number} -> {formatted_name}")
                    return formatted_name
            
            print(f"    文本层未找到，尝试OCR识别...")
            img_path = self.pdf_page_to_image(pdf_path)
            
            try:
                ocr_text = self.ocr_image(img_path)
                
                if not ocr_text or not ocr_text.strip():
                    print(f"  警告: OCR未识别到任何文本")
                    return None
                
                dorm_number = self.extract_dorm_number_from_text(ocr_text)
                
                if dorm_number:
                    formatted_name = self.format_dorm_name(dorm_number)
                    print(f"  从OCR识别到宿舍号: {dorm_number} -> {formatted_name}")
                    return formatted_name
                else:
                    print(f"  警告: 未识别到宿舍号")
                    if self.debug and ocr_text:
                        print(f"    [调试] OCR文本片段:")
                        safe_text = ocr_text.encode('ascii', errors='replace').decode('ascii')
                        print(safe_text[:800])
                    return None
                    
            finally:
                if os.path.exists(img_path):
                    os.unlink(img_path)
                
        except Exception as e:
            print(f"  错误处理 {os.path.basename(pdf_path)}: {str(e)}")
            import traceback
            if self.debug:
                traceback.print_exc()
            return None
    
    def rename_pdf(self, pdf_path, new_name, dry_run=True):
        if not new_name:
            return False
        
        dir_name = os.path.dirname(pdf_path)
        old_name = os.path.basename(pdf_path)
        
        new_filename = f"{new_name}.pdf"
        new_path = os.path.join(dir_name, new_filename)
        
        if pdf_path == new_path:
            print(f"  文件已为此名称: {old_name}")
            return True
        
        counter = 1
        while os.path.exists(new_path):
            new_filename = f"{new_name}_{counter}.pdf"
            new_path = os.path.join(dir_name, new_filename)
            counter += 1
        
        if dry_run:
            print(f"  [预览] 将重命名: {old_name} -> {new_filename}")
            return True
        
        try:
            os.rename(pdf_path, new_path)
            print(f"  已重命名: {old_name} -> {new_filename}")
            return True
        except Exception as e:
            print(f"  重命名失败: {str(e)}")
            return False
    
    def process_all(self, dry_run=True):
        print(f"开始扫描文件夹: {self.folder_path}")
        if self.debug:
            print("调试模式已开启")
        print("="*60)
        
        pdf_files = [f for f in os.listdir(self.folder_path) if f.lower().endswith('.pdf')]
        
        if not pdf_files:
            print("未找到PDF文件！")
            return
        
        print(f"找到 {len(pdf_files)} 个PDF文件\n")
        
        success_count = 0
        fail_count = 0
        
        for filename in pdf_files:
            pdf_path = os.path.join(self.folder_path, filename)
            
            dorm_name = self.process_single_pdf(pdf_path)
            
            if dorm_name:
                if self.rename_pdf(pdf_path, dorm_name, dry_run):
                    success_count += 1
                else:
                    fail_count += 1
            else:
                fail_count += 1
            
            print("-"*40)
        
        print("\n" + "="*60)
        print(f"处理完成！成功: {success_count}, 失败/未识别: {fail_count}")
        
        if dry_run:
            print("\n当前为预览模式，不会实际重命名文件。")
            print("如需实际重命名，请将 main() 中的 dry_run=True 改为 dry_run=False")


def main():
    folder_path = r"C:\Users\afany\Desktop\研究生第六党支部\示范宿舍"
    
    custom_tesseract_path = None
    
    renamer = DormPDFRenamer(
        folder_path, 
        zoom=2.0, 
        debug=True,
        tesseract_path=custom_tesseract_path
    )
    
    renamer.process_all(dry_run=True)


if __name__ == "__main__":
    main()
