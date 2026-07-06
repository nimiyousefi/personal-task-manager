# Personal Task Manager

## Overview

This project allows users to create and manage their personal tasks. Each user has their own account and can add, edit, delete, and organize tasks by priority and status.

## Tech Stack

* Python 3
* Flask
* SQLite
* HTML
* Bootstrap 5
* Jinja2

## Project Structure

The project follows a simple MVC architecture:

* **Model:** SQLite database (`users` and `tasks` tables)
* **View:** HTML templates inside the `templates` folder
* **Controller:** Flask routes in `app.py`

## Authentication

User authentication includes:

* Password hashing using `werkzeug.security`
* Session-based login
* `login_required` decorator to protect private pages

## Features

* User registration and login
* Create, edit, and delete tasks
* Mark tasks as completed
* Filter tasks by status and priority
* Dashboard with task statistics
* Flash messages for user feedback
* Users can only access their own tasks

## Project Files

```text
task_manager/
├── app.py
├── tasks.db
├── requirements.txt
├── README.md
└── templates/
    ├── base.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    └── task_form.html
```

## Running the Project

Install the required packages:


pip install flask werkzeug


Run the application:


python app.py


Then open:


http://127.0.0.1:5000


## Notes

This project was developed as a course assignment to practice Flask, authentication, SQLite, CRUD operations, and the MVC design pattern.
