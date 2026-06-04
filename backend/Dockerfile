FROM python:3.11-slim

# Install system deps for PyMuPDF and ReportLab
RUN apt-get update && apt-get install -y \
    libffi-dev \
    libmupdf-dev \
    fonts-wqy-microhei \
    fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create upload/output dirs
RUN mkdir -p uploads outputs

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "2"]
