import pytesseract
import os

print("="*50)
print("Check Tesseract OCR Environment")
print("="*50)

print(f"\n1. pytesseract version: {pytesseract.__version__}")
print(f"2. Default Tesseract path: {pytesseract.pytesseract.tesseract_cmd}")

common_paths = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    r"C:\Users\afany\AppData\Local\Programs\Tesseract-OCR\tesseract.exe",
    r"C:\Tesseract-OCR\tesseract.exe",
]

print("\n3. Checking common Tesseract installation paths:")
found_path = None
for path in common_paths:
    if os.path.exists(path):
        print(f"   [OK] Found: {path}")
        found_path = path
    else:
        print(f"   [--] Not found: {path}")

if found_path:
    pytesseract.pytesseract.tesseract_cmd = found_path
    try:
        langs = pytesseract.get_languages()
        print(f"\n4. Available languages: {langs}")
        if 'chi_sim' in langs or 'chi_tra' in langs:
            print("   [OK] Chinese language pack installed")
        else:
            print("   [--] Chinese language pack not found (need chi_sim)")
    except Exception as e:
        print(f"\n4. Failed to get languages: {e}")
else:
    print("\n4. Tesseract OCR installation not found")
    print("\nPlease install Tesseract OCR by following these steps:")
    print("1. Download Tesseract OCR installer from:")
    print("   https://github.com/UB-Mannheim/tesseract/wiki")
    print("2. During installation, check Chinese (Simplified) language pack")
    print("3. Add Tesseract path to system PATH after installation")
    print("   Or specify the path in script: pytesseract.pytesseract.tesseract_cmd = r'path\\tesseract.exe'")

print("\n" + "="*50)
