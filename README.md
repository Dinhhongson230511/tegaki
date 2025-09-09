# Tegaki AI - Nhận dạng chữ viết tay thông minh

## Tính năng chính

### 🚀 Nhận dạng Real-time (như Mazii.net)
- Nhận dạng ngay sau mỗi nét vẽ (100ms delay)
- Tự động làm mượt nét vẽ
- Phát hiện vẽ đè và tổng hợp nét trong cùng vùng
- Cập nhật kết quả liên tục

### 🎨 Tính năng vẽ
- **Clear**: Xóa toàn bộ canvas
- **Revert**: Hoàn tác nét vẽ cuối cùng  
- **Replay**: Phát lại quá trình vẽ với animation
- **Export**: Xuất XML, S-expression, PNG

### 🧠 Smart Mode
- Phân tích loại ký tự (Hiragana, Katakana, Kanji)
- Tìm từ có nghĩa trong từ điển
- Gợi ý và phân tích chi tiết

## Cách sử dụng

### 1. Khởi động Backend
```bash
cd tegaki-api
python3 server_smart.py
```

### 2. Khởi động Frontend  
```bash
python3 -m http.server 8080
```

### 3. Truy cập
Mở trình duyệt: `http://localhost:8080/index_improved.html`

## Cơ chế hoạt động

### Mazii-style Recognition
1. **Stroke completion**: Mỗi khi hoàn thành nét vẽ
2. **Auto smooth**: Tự động làm mượt nét vẽ  
3. **Overlap detection**: Phát hiện vẽ đè lên vùng cũ
4. **Merge strokes**: Tổng hợp nét trong cùng vùng
5. **Real-time API**: Gửi request nhận dạng ngay lập tức
6. **Update UI**: Cập nhật kết quả real-time

### Xử lý vẽ đè
- Phát hiện nét mới overlap với nét cũ (threshold: 30px)
- Tự động merge vào cùng nhóm stroke
- Re-smooth toàn bộ nhóm stroke
- Trigger nhận dạng lại cho kết quả chính xác

## Files chính

- `index_improved.html`: Giao diện cải tiến
- `tegaki-canvas.js`: Engine vẽ theo chuẩn tegaki-webcanvas
- `server_smart.py`: Backend API với logic tối ưu

## So sánh với Mazii.net

| Tính năng | Mazii.net | Tegaki AI |
|-----------|-----------|-----------|
| Real-time recognition | ✅ | ✅ |
| Stroke overlap handling | ✅ | ✅ |
| Auto smoothing | ✅ | ✅ |
| Export formats | ❌ | ✅ XML/S-exp/PNG |
| Replay animation | ❌ | ✅ |
| Smart analysis | ❌ | ✅ |
