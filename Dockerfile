FROM modelscope-registry.cn-beijing.cr.aliyuncs.com/modelscope-repo/python:3.10

# 中文字体：表情包配文渲染必需
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-wqy-zenhei \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .
# 阿里云 pip 镜像：创空间构建机上更快更稳
RUN pip install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ \
    fastapi uvicorn pillow python-multipart requests

# 创空间平台规定：必须监听 0.0.0.0:7860（8080 被平台进程占用，端口不可改）
ENV MEME_HOST=0.0.0.0 \
    MEME_PORT=7860
EXPOSE 7860

CMD ["python3", "run.py"]
