from lib.datetime_extension import get_date_range
from lib.log import log
from lib.day_type import Day_Type


def demo_file_paths():
    """預設的檔案路徑陣列

    Returns:
        file_paths (array): 回傳檔案位置陣列
    """
    return [
        "C:\\Users\\source\\字詞庫\\2020_1.txt",
        "C:\\Users\\source\\字詞庫\\2020_2.txt",
        "C:\\Users\\source\\字詞庫\\2021_1.txt",
        "C:\\Users\\source\\字詞庫\\2022_1.txt",
        "C:\\Users\\source\\字詞庫\\2022_2.txt",
        "C:\\Users\\source\\字詞庫\\2023_1.txt",
        "C:\\Users\\source\\字詞庫\\2024_1.txt",
        "C:\\Users\\source\\字詞庫\\2024_2.txt",
    ]


def read_txt_to_dict_and_keys_array(file_paths):
    """讀取 txt 檔案，將每行格式 [詞語 詞頻 詞性] 儲存成字典，重複的 key 自動略過
    key 是詞語
    value 是 [詞語 詞頻 詞性]

    Args:
        file_paths (array): txt 檔案的路徑。

    Returns:
        tuple: 包含儲存詞語資訊的字典 (dict) 和詞語組成的陣列 (list)。
               如果檔案讀取失敗或格式不正確，則返回 (None, None)。
    """

    word_dict = {}
    word_array = []

    try:
        for file_path in file_paths:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:  # 忽略空行
                        parts = line.split()
                        if len(parts) >= 1:
                            word = parts[0]

                            if word not in word_dict:
                                word_dict[word] = line

    except FileNotFoundError:
        print(f"錯誤：檔案 '{file_path}' 未找到。")
        return None, None
    except Exception as e:
        print(f"讀取檔案時發生錯誤：{e}")
        return None, None

    word_array = list(word_dict.keys())
    return word_dict, word_array


def organize_file():
    file_paths = demo_file_paths()

    word_dictionary, word_list = read_txt_to_dict_and_keys_array(file_paths)

    if word_dictionary:
        print("詞語字典:")
        for key, value in word_dictionary.items():
            print(f"{key}: {value}")

    if word_list:
        print("\n詞語陣列 (keys):")
        print(word_list)

    # 建立一個測試檔案
    new_dict_path = ".\\dict.txt"
    with open(new_dict_path, "w", encoding="utf-8") as f:
        if word_list:
            for item in word_list:
                f.write(f"{item}\n")

    new_dict_segment_path = ".\\dict.segment.txt"
    with open(new_dict_segment_path, "w", encoding="utf-8") as f:
        if word_dictionary:
            for key, value in word_dictionary.items():
                f.write(f"{value}\n")
