FROM python:3.12-slim
WORKDIR /app

# 安装依赖（先拷贝 requirements 以利用镜像层缓存）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

# 默认以 gunicorn + gevent 启动 Web 服务；worker 在 docker-compose 中覆盖 command
CMD ["gunicorn", "-k", "gevent", "-w", "1", "-b", "0.0.0.0:5000", \
     "--worker-connections", "1000", "--timeout", "60", "--log-level", "info", "wsgi:app"]
