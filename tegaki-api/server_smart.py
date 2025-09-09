from flask import Flask, request, jsonify
from flask_cors import CORS
from tegaki.character import Character, Stroke, Point
import tegakiwagomu
import wagomu
import re

app = Flask(__name__)
CORS(app)

# Từ điển cơ bản cho nhận dạng cụm từ
JAPANESE_WORDS = {
    "こんにちは": "xin chào",
    "ありがとう": "cảm ơn", 
    "さようなら": "tạm biệt",
    "おはよう": "chào buổi sáng",
    "すみません": "xin lỗi",
    "はじめまして": "rất vui được gặp",
    "愛される": "được yêu thương",
    "愛": "tình yêu",
    "日本": "Nhật Bản",
    "学校": "trường học",
    "先生": "giáo viên",
    "学生": "học sinh",
    "友達": "bạn bè",
    "家族": "gia đình",
    "仕事": "công việc",
    "勉強": "học tập",
    "食べ物": "đồ ăn",
    "飲み物": "đồ uống",
    "今日": "hôm nay",
    "明日": "ngày mai",
    "昨日": "hôm qua"
}

def analyze_character_sequence(chars):
    """Phân tích chuỗi ký tự để tìm từ có nghĩa"""
    if not chars:
        return []
    
    # Ghép tất cả ký tự thành chuỗi
    text = "".join(chars)
    
    # Tìm từ khớp trong từ điển
    matches = []
    for word, meaning in JAPANESE_WORDS.items():
        if word in text:
            matches.append(f"{word} ({meaning})")
    
    # Nếu không tìm thấy từ, trả về ký tự riêng lẻ
    if not matches:
        return chars
    
    return matches

def detect_character_type(char):
    """Phát hiện loại ký tự: hiragana, katakana, kanji, số"""
    if re.match(r'[\u3040-\u309F]', char):
        return "hiragana"
    elif re.match(r'[\u30A0-\u30FF]', char):
        return "katakana"  
    elif re.match(r'[\u4E00-\u9FAF]', char):
        return "kanji"
    elif re.match(r'[0-9]', char):
        return "number"
    else:
        return "other"

def segment_strokes_by_position(strokes):
    """Phân đoạn strokes thành các ký tự dựa trên vị trí"""
    if not strokes:
        return []
    
    if len(strokes) == 1:
        return [strokes]  # Single stroke = single character
    
    # Tính toán bounding box cho mỗi stroke
    stroke_boxes = []
    for i, stroke in enumerate(strokes):
        if not stroke:
            continue
        xs = [point[0] for point in stroke]
        ys = [point[1] for point in stroke]
        stroke_boxes.append({
            'index': i,
            'left': min(xs),
            'right': max(xs),
            'top': min(ys),
            'bottom': max(ys),
            'center_x': (min(xs) + max(xs)) / 2,
            'center_y': (min(ys) + max(ys)) / 2,
            'width': max(xs) - min(xs),
            'height': max(ys) - min(ys)
        })
    
    if not stroke_boxes:
        return []
    
    # Nhóm strokes có overlap hoặc gần nhau
    characters = []
    used_strokes = set()
    
    for i, box in enumerate(stroke_boxes):
        if i in used_strokes:
            continue
            
        current_char = [box]
        used_strokes.add(i)
        
        # Tìm các strokes gần với stroke hiện tại
        for j, other_box in enumerate(stroke_boxes):
            if j in used_strokes or j <= i:
                continue
            
            # Kiểm tra khoảng cách
            distance_x = abs(box['center_x'] - other_box['center_x'])
            distance_y = abs(box['center_y'] - other_box['center_y'])
            
            # Nếu gần nhau thì coi là cùng ký tự
            if distance_x < 80 and distance_y < 80:
                current_char.append(other_box)
                used_strokes.add(j)
        
        characters.append(current_char)
    
    # Chuyển đổi về dạng strokes
    result = []
    for char_strokes in characters:
        char_stroke_data = []
        for stroke_info in char_strokes:
            char_stroke_data.append(strokes[stroke_info['index']])
        result.append(char_stroke_data)
    
    return result

def recognize_character_sequence(strokes, recognizer, n_results=10):
    """Nhận dạng chuỗi ký tự từ strokes - trả về nhiều kết quả"""
    # Phân đoạn strokes thành các ký tự
    character_strokes = segment_strokes_by_position(strokes)
    
    if not character_strokes:
        return []
    
    all_results = []
    
    for char_strokes in character_strokes:
        try:
            # Tạo tegaki writing cho ký tự này
            char = Character()
            writing = char.get_writing()
            
            for stroke_data in char_strokes:
                stroke = Stroke()
                for x, y in stroke_data:
                    point = Point(int(round(x)), int(round(y)))
                    stroke.append_point(point)
                writing.append_stroke(stroke)
            
            # Nhận dạng ký tự
            n_strokes = writing.get_n_strokes()
            feat = recognizer.get_features(writing)
            nfeat = len(feat)
            nvectors = int(nfeat // 4)
            
            if nvectors == 0:
                all_results.append(["?"])
                continue
            
            ch = wagomu.Character(nvectors, n_strokes)
            for i in range(nfeat):
                ch.set_value(i, feat[i])
            
            res = recognizer._recognizer.recognize(ch, n_results)
            
            # Lấy top results
            char_results = []
            for i in range(min(n_results, res.get_size())):
                unicode_val = res.get_unicode(i)
                if unicode_val > 0:
                    char_results.append(chr(unicode_val))
            
            if not char_results:
                char_results = ["?"]
                
            all_results.append(char_results)
                
        except Exception as e:
            print(f"Error recognizing character: {e}")
            all_results.append(["?"])
    
    return all_results

def smart_recognition_analysis(chars):
    """Phân tích thông minh kết quả nhận dạng"""
    if not chars:
        return {"characters": [], "words": [], "analysis": "Không có ký tự"}
    
    # Phân loại từng ký tự
    char_analysis = []
    for char in chars:
        char_type = detect_character_type(char)
        char_analysis.append({"char": char, "type": char_type})
    
    # Tìm từ có nghĩa
    words = analyze_character_sequence(chars)
    
    # Tạo phân tích tổng hợp
    types = [item["type"] for item in char_analysis]
    type_summary = ", ".join(set(types))
    
    return {
        "characters": char_analysis,
        "words": words,
        "analysis": f"Phát hiện: {type_summary}",
        "suggestion": "Thử vẽ từng ký tự riêng biệt để nhận dạng chính xác hơn"
    }

print("Loading Tegaki recognizers...")

# Load model Japanese và Chinese
try:
    recognizer_jp = tegakiwagomu.WagomuRecognizer()
    recognizer_jp.open("/usr/share/tegaki/models/wagomu/japanese/tegaki-wagomu-japanese-0.3/handwriting-ja.model")

    recognizer_cn = tegakiwagomu.WagomuRecognizer()
    recognizer_cn.open("/usr/share/tegaki/models/wagomu/chinese/tegaki-wagomu-simplified-chinese-0.3/handwriting-zh_CN.model")

    print("Models loaded successfully.")
except Exception as e:
    print(f"Error loading models: {e}")
    # Fallback to mock if models fail
    recognizer_jp = None
    recognizer_cn = None

@app.route("/recognize", methods=["POST"])
def recognize():
    data = request.json
    strokes = data.get("strokes", [])
    n_results = data.get("n_results", 10)
    language = data.get("language", "japanese")
    smart_mode = data.get("smart_mode", False)

    if not strokes:
        return jsonify({"candidates": [], "sequence_candidates": []})

    print(f"Received request: strokes={len(strokes)}, language={language}, smart_mode={smart_mode}", flush=True)
    
    # Use mock if recognizers not loaded
    if recognizer_jp is None:
        print("Using mock - recognizers not loaded", flush=True)
        mock_results = [["あ", "い", "う", "え", "お"]]
        return jsonify({
            "candidates": mock_results[0],
            "sequence_candidates": mock_results[0][:3],
            "top_choice": mock_results[0][0]
        })

    try:
        recognizer = recognizer_jp if language == "japanese" else recognizer_cn

        # Nhận dạng và trả về nhiều kết quả
        all_char_results = recognize_character_sequence(strokes, recognizer, n_results)
        
        # Tạo danh sách candidates cho ký tự cuối
        current_candidates = all_char_results[-1] if all_char_results else ["?"]
        
        # Tạo sequence candidates (kết hợp các ký tự)
        sequence_candidates = []
        if len(all_char_results) == 1:
            # Chỉ có 1 ký tự
            sequence_candidates = current_candidates[:5]
        else:
            # Nhiều ký tự - tạo combinations
            base_chars = [results[0] for results in all_char_results[:-1]]
            base_text = "".join(base_chars)
            
            for candidate in current_candidates[:5]:
                sequence_candidates.append(base_text + candidate)
        
        # Tìm từ trong từ điển
        found_words = []
        for seq in sequence_candidates:
            for word, meaning in JAPANESE_WORDS.items():
                if word == seq:
                    found_words.append(f"{word} ({meaning})")
        
        # Phân tích smart nếu được bật
        analysis = None
        if smart_mode and sequence_candidates:
            top_sequence = sequence_candidates[0]
            analysis = smart_recognition_analysis(list(top_sequence))
        
        return jsonify({
            "candidates": current_candidates,
            "sequence_candidates": sequence_candidates,
            "found_words": found_words,
            "smart_analysis": analysis,
            "top_choice": sequence_candidates[0] if sequence_candidates else "?",
            "mode": "mazii_style"
        })

    except Exception as e:
        print(f"Recognition error: {e}", flush=True)
        return jsonify({
            "candidates": ["ERROR"],
            "sequence_candidates": ["ERROR"],
            "top_choice": "ERROR"
        })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9090)
