FROM public.ecr.aws/amazonlinux/amazonlinux:latest
FROM python:3.12 AS base

# Setup env
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1


FROM base AS python-deps


# Install pipenv and compilation dependencies
RUN pip install pipenv
RUN apt-get update && apt-get upgrade && sudo apt-get install python3.11-dev
RUN apt-get install -y --no-install-recommends gcc
RUN apt-get install wkhtmltopdf
RUN apt-get install uwsgi
RUN apt-get install nginx

# Install python dependencies in /.venv
COPY Pipfile .
COPY Pipfile.lock .

COPY nginx.conf /etc/nginx/nginx.conf
RUN ln -s /etc/nginx/nginx.conf /etc/nginx/sites-enabled/

RUN PIPENV_VENV_IN_PROJECT=1 pipenv install --deploy




FROM base AS runtime

# Copy virtual env from python-deps stage
COPY --from=python-deps /.venv /.venv
ENV PATH="/.venv/bin:$PATH"

WORKDIR /app

COPY . .

# Create a non-root user (recommended for security)
RUN useradd -m django_user

# Ensure the database file and directory exist
RUN mkdir -p /app/db && touch /app/db.sqlite3

# Grant ownership to the new user
RUN chown -R django_user:django_user /app && chmod -R 777 /app/db.sqlite3

# Switch to the new user
USER django_user


EXPOSE 8080

# Run Django’s development server
# CMD ["python3", "manage.py", "runserver"]
CMD ["python3", "manage.py", "runserver", "0.0.0.0:8080"]