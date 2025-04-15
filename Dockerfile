FROM python:3.12

RUN apt-get update \
    && apt-get install -y \
        curl \
        libxrender1 \
        libjpeg62-turbo \
        fontconfig \
        libxtst6 \
        xfonts-75dpi \
        xfonts-base \
        xz-utils

# set work directory
WORKDIR /usr/src/app

# set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# install dependencies
RUN pip3 install --upgrade pip
COPY ./requirements.txt .

RUN pip3 install -r requirements.txt
RUN apt-get update \
    && apt-get install -y \
        curl \
        libxrender1 \
        libjpeg62-turbo \
        fontconfig \
        libxtst6 \
        xfonts-75dpi \
        xfonts-base \
        xz-utils
RUN apt-get install -y wkhtmltopdf 
RUN pip3 install uwsgi

# copy project
COPY . .

EXPOSE 8080

# CMD ["python3", "manage.py", "runserver", "0.0.0.0:8080"]
CMD ["uwsgi", "--http", "0.0.0.0:8080", "--module", "config.wsgi"]