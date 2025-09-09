# =============================
# Dockerfile Tegaki Wagomu API
# =============================

FROM python:3.10-slim

# 1️⃣ Cài đặt hệ thống dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    swig \
    libgtk-3-dev \
    libatk1.0-dev \
    libcups2-dev \
    libgdk-pixbuf-xlib-2.0-dev \
    libpango1.0-dev \
    python3-dev \
    python3-pip \
    python3-setuptools \
    python3-wheel \
    unzip \
    wget \
    && rm -rf /var/lib/apt/lists/*

# 2️⃣ Cài đặt Python libs
RUN pip install --upgrade pip
RUN pip install numpy scipy matplotlib flask flask-cors


# Copy toàn bộ thư mục dự án vào container
COPY . /app
WORKDIR /app

# 3️⃣ Cài đặt Tegaki Python và Engine Wagomu ở chế độ editable
# Sử dụng cờ "-e" để đảm bảo các module được tìm thấy
RUN pip install -e ./tegaki-python
RUN pip install -e ./tegaki-engines/tegaki-wagomu

# 4️⃣ Giải nén models (Chinese + Japanese) và xóa tệp tạm
RUN mkdir -p /usr/share/tegaki/models/wagomu && \
    unzip /app/models/wagomu/chinese.zip -d /usr/share/tegaki/models/wagomu/chinese && \
    unzip /app/models/wagomu/japanese.zip -d /usr/share/tegaki/models/wagomu/japanese && \
    rm /app/models/wagomu/chinese.zip /app/models/wagomu/japanese.zip

# 5️⃣ Thiết lập thư mục làm việc cho API server
WORKDIR /app/tegaki-api

# 6️⃣ Mở port 5000 cho frontend gửi dữ liệu
EXPOSE 9090

# 7️⃣ Chạy Flask server với smart recognition
CMD ["python3", "server_smart.py"]