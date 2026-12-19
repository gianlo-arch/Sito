FROM pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV VORTICE_OUTPUTS=/data HF_HOME=/models
VOLUME ["/data", "/models"]
EXPOSE 7860
WORKDIR /app/backend
CMD ["python", "app.py"]
