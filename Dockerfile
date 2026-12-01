FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src
EXPOSE 8501
CMD ["sh", "-c", "streamlit run src/biciradar/dashboard.py --server.address 0.0.0.0 --server.port ${PORT:-8501}"]
