from flask import Flask, request, jsonify
from flask_cors import CORS
from tegaki.character import Character, Stroke, Point
import tegakiwagomu
import wagomu

app = Flask(__name__)
CORS(app)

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
    n_results = data.get("n_results", 5)
    language = data.get("language", "japanese")

    if not strokes:
        return jsonify({"results": []})

    print(f"Received request: strokes={len(strokes)}, language={language}", flush=True)
    print(f"Recognizer status: jp={recognizer_jp is not None}, cn={recognizer_cn is not None}", flush=True)
    
    # Use mock if recognizers not loaded
    if recognizer_jp is None:
        print("Using mock - recognizers not loaded")
        if language == "japanese":
            mock_results = ["あ", "か", "さ", "た", "な"]
        else:
            mock_results = ["一", "二", "三", "四", "五"]
        return jsonify({"results": mock_results[:n_results]})

    print(f"Using real recognizer for {language}")
    try:
        recognizer = recognizer_jp if language == "japanese" else recognizer_cn

        # Tạo tegaki writing
        char = Character()
        writing = char.get_writing()
        
        for stroke_data in strokes:
            stroke = Stroke()
            for x, y in stroke_data:
                point = Point(int(round(x)), int(round(y)))
                stroke.append_point(point)
            writing.append_stroke(stroke)

        # Sử dụng tegaki recognizer với fix
        # Fix lỗi nvectors phải là int
        n_strokes = writing.get_n_strokes()
        feat = recognizer.get_features(writing)
        nfeat = len(feat)
        nvectors = int(nfeat / 4)  # VECTOR_DIMENSION_MAX = 4
        
        import wagomu
        ch = wagomu.Character(nvectors, n_strokes)
        for i in range(nfeat):
            ch.set_value(i, feat[i])
        
        res = recognizer._recognizer.recognize(ch, n_results)
        
        recognized_chars = []
        for i in range(res.get_size()):
            unicode_val = res.get_unicode(i)
            char = chr(unicode_val) if unicode_val > 0 else "?"
            recognized_chars.append(char)

        return jsonify({"results": recognized_chars})

    except Exception as e:
        print(f"Recognition error: {e}", flush=True)
        print(f"Error type: {type(e)}", flush=True)
        import traceback
        traceback.print_exc()
        # Fallback to mock on error
        if language == "japanese":
            mock_results = ["ERROR_JP", str(e)[:10]]
        else:
            mock_results = ["ERROR_CN", str(e)[:10]]
        return jsonify({"results": mock_results[:n_results]})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9090)
