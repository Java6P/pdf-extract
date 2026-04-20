import os
import re
import fitz
import tempfile
from paddleocr import PaddleOCR

class DormPDFRenamer:
    def __init__(self, folder_path, zoom=2.0, debug=False):
        self.folder_path = folder_path
        self.zoom = zoom
        self.debug = debug
        self.ocr = PaddleOCR(use_textline_orientation=True, lang='ch')
        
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
    
    def extract_dorm_number_from_text(self, text):
        if not text:
            return None
        
        if self.debug:
            print(f"    [调试] 识别到的文本片段:")
            lines = text.split('\n')
            for i, line in enumerate(lines[:20]):
                if line.strip():
                    print(f"      {i+1}: {line.strip()}")
        
        patterns = [
            r'申报宿舍[:：\s]*([0-9]+#[A-Za-z]?[0-9]+)',
            r'申报宿舍[:：\s]*([0-9]+[#号楼栋\-][A-Za-z]?[0-9]+)',
            r'宿舍号?[:：\s]*([0-9]+#[A-Za-z]?[0-9]+)',
            r'宿舍[:：\s]*([0-9]+[#号楼栋\-][A-Za-z]?[0-9]+)',
            r'([0-9]+#[A-Za-z][0-9]+)',
            r'([0-9]+号楼?[A-Za-z]?[0-9]+)',
            r'([0-9]+[#\-][A-Za-z][0-9]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                if self.debug:
                    print(f"    [调试] 匹配到模式 '{pattern}': {match.group(1)}")
                return match.group(1)
        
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
                result = self.ocr.ocr(img_path)
                
                if self.debug:
                    print(f"    [调试] OCR原始结果:")
                    if result and result[0]:
                        for i, line in enumerate(result[0]):
                            if line and len(line) >= 2:
                                text = line[1][0] if isinstance(line[1], tuple) else str(line[1])
                                print(f"      {i+1}: {text}")
                
                full_text = ""
                if result and result[0]:
                    for line in result[0]:
                        if line and len(line) >= 2:
                            text = line[1][0] if isinstance(line[1], tuple) else str(line[1])
                            full_text += text + "\n"
                
                dorm_number = self.extract_dorm_number_from_text(full_text)
                
                if dorm_number:
                    formatted_name = self.format_dorm_name(dorm_number)
                    print(f"  从OCR识别到宿舍号: {dorm_number} -> {formatted_name}")
                    return formatted_name
                else:
                    print(f"  警告: 未识别到宿舍号")
                    if self.debug and full_text:
                        print(f"    [调试] 完整OCR文本:")
                        print(full_text[:500])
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
    
    renamer = DormPDFRenamer(folder_path, zoom=2.0, debug=True)
    
    renamer.process_all(dry_run=True)


if __name__ == "__main__":
    main()
