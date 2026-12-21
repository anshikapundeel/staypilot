import os
SECRET_KEY = os.getenv("SECRET_KEY", "local-demo-only")
DEBUG = True
ALLOWED_HOSTS = ["*"]
ROOT_URLCONF = "stay.views"
INSTALLED_APPS = ["django.contrib.auth", "django.contrib.contenttypes", "rest_framework", "stay"]
MIDDLEWARE = []
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
REST_FRAMEWORK = {"DEFAULT_AUTHENTICATION_CLASSES": []}
if os.getenv("DB_HOST"):
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "HOST": os.environ["DB_HOST"], "NAME": "stay", "USER": "stay", "PASSWORD": "stay"}}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "db.sqlite3"}}
