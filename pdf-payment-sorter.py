import os
import re
import shutil
import time
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, scrolledtext
import PyPDF2
from PyPDF2 import PdfMerger

def log_msg(msg):
    text_area.insert(tk.END, msg + "\n")
    text_area.see(tk.END)
    root.update()

def select_folder():
    folder_path = filedialog.askdirectory()
    if folder_path:
        entry_path.delete(0, tk.END)
        entry_path.insert(0, folder_path)

def run_sorting():
    source_folder = entry_path.get()
    if not os.path.exists(source_folder):
        log_msg("Ошибка: Указанная папка не существует!")
        return

    log_msg("\n--- Запуск сортировки и переименования ---")
    for filename in os.listdir(source_folder):
        if filename.endswith(".pdf"):
            file_path = os.path.join(source_folder, filename)
            period_found = None
            doc_num = "БН"
            doc_date = "БД"
            
            try:
                with open(file_path, "rb") as file:
                    reader = PyPDF2.PdfReader(file)
                    page = reader.pages[0]
                    text = page.extract_text()
                    
                    match_period = re.search(r"за\s+([а-яА-ЯёЁ]+)\s+(\d{4})", text, re.IGNORECASE)
                    if match_period:
                        period_found = f"{match_period.group(1).strip().lower()} {match_period.group(2).strip()}"
                    
                    header_text = text[:500]
                    match_header = re.search(r"(\d{2}\.\d{2}\.\d{4})\s+(\d+)", header_text)
                    if match_header:
                        doc_date = match_header.group(1)
                        doc_num = match_header.group(2)
            except Exception as e:
                log_msg(f"[ОШИБКА] Не удалось прочитать {filename}: {e}")
                continue
                
            time.sleep(0.1)
            
            if period_found:
                period_folder = os.path.join(source_folder, period_found)
                if not os.path.exists(period_folder):
                    os.makedirs(period_folder)
                    
                base_new_name = f"Платежное поручение № {doc_num} от {doc_date} за {period_found}"
                new_file_name = f"{base_new_name}.pdf"
                new_file_path = os.path.join(period_folder, new_file_name)
                
                counter = 1
                while os.path.exists(new_file_path):
                    new_file_name = f"{base_new_name} ({counter}).pdf"
                    new_file_path = os.path.join(period_folder, new_file_name)
                    counter += 1
                
                try:
                    shutil.move(file_path, new_file_path)
                    log_msg(f"[УСПЕХ] Файл переименован в '{new_file_name}' и перемещен.")
                except Exception as e:
                    log_msg(f"[ОШИБКА] Не удалось переместить {filename}: {e}")
            else:
                log_msg(f"[ПРОПУСК] В файле {filename} не найден период.")
    log_msg("--- Сортировка завершена ---")

def run_numbering():
    source_folder = entry_path.get()
    if not os.path.exists(source_folder):
        log_msg("Ошибка: Указанная папка не существует!")
        return

    log_msg("\n--- Запуск хронологической нумерации ---")
    files_with_dates = []
    
    for filename in os.listdir(source_folder):
        if filename.endswith(".pdf"):
            match = re.search(r"от (\d{2}\.\d{2}\.\d{4})", filename)
            if match:
                date_str = match.group(1)
                try:
                    file_date = datetime.strptime(date_str, "%d.%m.%Y")
                    full_path = os.path.join(source_folder, filename)
                    files_with_dates.append((full_path, file_date, filename))
                except ValueError:
                    log_msg(f"[ПРОПУСК] Ошибка распознавания даты в файле: {filename}")
            else:
                log_msg(f"[ПРОПУСК] Не найдена дата в названии файла: {filename}")

    files_with_dates.sort(key=lambda x: x[1])
    
    for index, item in enumerate(files_with_dates, start=1):
        full_path, file_date, filename = item
        clean_filename = re.sub(r"^\d+ - ", "", filename)
        new_filename = f"{index} - {clean_filename}"
        new_full_path = os.path.join(source_folder, new_filename)
        
        try:
            os.rename(full_path, new_full_path)
            log_msg(f"[{index}] Переименован: {new_filename}")
        except Exception as e:
            log_msg(f"[ОШИБКА] Не удалось переименовать файл {filename}: {e}")
    log_msg("--- Нумерация завершена ---")

def run_merging():
    source_folder = entry_path.get()
    if not os.path.exists(source_folder):
        log_msg("Ошибка: Указанная папка не существует!")
        return

    log_msg("\n--- Запуск склейки файлов в один PDF ---")
    output_filename = os.path.join(os.path.dirname(source_folder), "Сводный_реестр_платежей.pdf")
    merger = PdfMerger()
    pdf_files = []

    for filename in os.listdir(source_folder):
        if filename.endswith(".pdf"):
            pdf_files.append(filename)

    def get_file_number(fname):
        match = re.search(r"^(\d+)", fname)
        if match:
            return int(match.group(1))
        return 999999

    pdf_files.sort(key=get_file_number)

    for filename in pdf_files:
        file_path = os.path.join(source_folder, filename)
        try:
            merger.append(file_path)
            log_msg(f"Пришит документ: {filename}")
        except Exception as e:
            log_msg(f"[ОШИБКА] Не удалось пришить {filename}: {e}")

    log_msg("Формирую итоговый PDF-документ. Пожалуйста, подождите...")
    try:
        with open(output_filename, "wb") as output_file:
            merger.write(output_file)
        log_msg(f"УСПЕХ! Итоговый документ сохранен рядом с вашей исходной папкой: {output_filename}")
    except Exception as e:
        log_msg(f"Ошибка при сохранении итогового файла: {e}")
    finally:
        merger.close()
    log_msg("--- Склейка завершена ---")

root = tk.Tk()
root.title("Инструмент работы с платежными поручениями")
root.geometry("750x550")

frame_top = tk.Frame(root, pady=15)
frame_top.pack(fill=tk.X)

lbl_path = tk.Label(frame_top, text="Путь к папке:")
lbl_path.pack(side=tk.LEFT, padx=10)

entry_path = tk.Entry(frame_top, font=("Arial", 10))
entry_path.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

btn_browse = tk.Button(frame_top, text="Обзор...", command=select_folder, font=("Arial", 10))
btn_browse.pack(side=tk.LEFT, padx=10)

frame_buttons = tk.Frame(root, pady=10)
frame_buttons.pack(fill=tk.X)

btn_sort = tk.Button(frame_buttons, text="1. Сортировка по папкам", command=run_sorting, font=("Arial", 10, "bold"), height=2)
btn_sort.pack(side=tk.LEFT, padx=10, expand=True, fill=tk.X)

btn_number = tk.Button(frame_buttons, text="2. Сплошная нумерация", command=run_numbering, font=("Arial", 10, "bold"), height=2)
btn_number.pack(side=tk.LEFT, padx=10, expand=True, fill=tk.X)

btn_merge = tk.Button(frame_buttons, text="3. Склейка в один PDF", command=run_merging, font=("Arial", 10, "bold"), height=2)
btn_merge.pack(side=tk.LEFT, padx=10, expand=True, fill=tk.X)

text_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, font=("Consolas", 9))
text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
text_area.insert(tk.END, "Добро пожаловать! Выберите папку с платежными поручениями через кнопку «Обзор...» и нажмите на нужное действие.\n\n")

root.mainloop()