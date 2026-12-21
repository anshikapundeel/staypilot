FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["sh","-c","python manage.py migrate && python manage.py seed && python manage.py runserver 0.0.0.0:8000"]
